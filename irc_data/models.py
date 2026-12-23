import irc.client
from django.db import models

from irc_data import utils


class Network(models.Model):
    name = models.CharField(max_length=50)
    nickname = models.CharField(max_length=50)
    nickserv_password = models.CharField(max_length=50, null=True, blank=True)
    connected = models.BooleanField(default=False)

    def __str__(self) -> str:
        return self.name

    def _get_motd(self):
        start: Event = self.events.filter(type='motdstart').first()
        end: Event = self.events.filter(type='endofmotd').first()
        if not start or not end:
            raise RuntimeError('MOTD not found')
        lines = self.events.filter(type='motd', time__gte=start.time.isoformat(),
                                   time__lte=end.time.isoformat()).order_by('time')
        return start, end, lines

    def motd(self):
        try:
            start, end, lines = self._get_motd()
        except RuntimeError:
            return ''
        # start: Event = self.events.filter(type='motdstart').last()
        # end: Event = self.events.filter(type='endofmotd').last()
        # lines = self.events.filter(type='motd', time__gte=start.time.isoformat(), time__lte=end.time.isoformat())
        motd = start.arguments[0] + "\n"
        for line in lines:
            motd += utils.message_format(line.arguments[0]) + "<br />\n"
        motd += end.arguments[0]
        return motd

    def motd_plain(self):
        try:
            start, end, lines = self._get_motd()
        except RuntimeError:
            return ''
        motd = start.arguments[0] + "\n"
        for line in lines:
            motd += utils.message_format_basic(line.arguments[0]) + "\n"
        motd += end.arguments[0]
        return motd

    def current_server(self):
        event = self.events.filter(type='yourhost').last()
        if event:
            return event.arguments[0]
        else:
            return ''


class Server(models.Model):
    network = models.ForeignKey(Network, on_delete=models.CASCADE, related_name='servers')
    hostname = models.CharField(unique=True, max_length=255)
    ssl = models.BooleanField(default=False)
    custom_port = models.IntegerField(null=True, blank=True)

    @property
    def port(self):
        if self.custom_port:
            return self.custom_port
        if self.ssl:
            return 6697
        else:
            return 6667


class Channel(models.Model):
    network = models.ForeignKey(Network, on_delete=models.CASCADE, related_name='channels')
    name = models.CharField(max_length=50)
    key = models.CharField(max_length=50, blank=True, null=True)
    auto_join = models.BooleanField(default=True)
    joined = models.BooleanField(default=False)

    class Meta:
        unique_together = ['network', 'name']
        ordering =['network__name', 'name']

    def __str__(self) -> str:
        return f'{self.name} ({self.network.name})'

    def topic(self):
        events = self.network.events.filter(type='currenttopic')
        for event in events:
            channel, topic = event.arguments
            if channel == self.name:
                return topic
        return ''

    def last_message(self):
        return self.messages.last()


class Message(models.Model):
    channel = models.ForeignKey(Channel, on_delete=models.CASCADE, related_name='messages')
    username = models.TextField()
    received = models.DateTimeField(auto_now_add=True)
    message = models.TextField()

    def message_encode(self):
        return utils.message_format(self.message)

    class Meta:
        ordering = ['received']


class Event(models.Model):
    time = models.DateTimeField(auto_now_add=True)
    network = models.ForeignKey(Network, on_delete=models.CASCADE, related_name='events')
    type = models.TextField()
    source = models.TextField(null=True, blank=True)
    target = models.TextField(null=True, blank=True)
    arguments = models.JSONField()
    tags = models.JSONField()

    def message(self):
        if self.type in ['quit', 'join']:
            return self.source
        elif self.type in ['error']:
            return self.target
        else:
            return self.arguments

    @classmethod
    def from_event(cls, network: Network, event: irc.client.Event):
        event_obj = cls(
            network=network,
            type=event.type,
            source=event.source,
            target=event.target,
            arguments=event.arguments,
            tags=event.tags,
        )
        return event_obj

    class Meta:
        ordering = ['-time']
