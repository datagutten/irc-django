#! /usr/bin/env python
import datetime
import functools
import logging
import ssl

import irc.bot
import irc.connection
import irc.strings
from irc.client import ip_numstr_to_quad, Event, ServerConnection
from jaraco.stream import buffer

from irc_data import models

irc.client.ServerConnection.buffer_class = buffer.LenientDecodingLineBuffer

logger = logging.getLogger(__name__)


# noinspection unused-parameter
class LoggerBot(irc.bot.SingleServerIRCBot):
    channel: str
    channel_objs: dict[str, models.Channel]
    network: models.Network
    server: str
    _last_event: datetime.datetime
    ping_timeout: int = 300

    @classmethod
    def create(cls, network: models.Network):
        if not network.servers.exists():
            raise RuntimeError(f'Network {network.name} has no servers')
        servers = [(server.hostname, server.port) for server in network.servers.all()]

        obj = cls(servers, network.nickname, network.nickname)
        obj.network = network
        obj.channel_objs = {channel.name: channel for channel in network.channels.all()}
        obj._set_disconnected()

        return obj

    def _dispatcher(self, connection: ServerConnection, event: Event):
        """
        Dispatch events to on_<event.type> method, if present.
        """
        logger.debug("_dispatcher: %s", event.type)

        self._last_event = datetime.datetime.now()
        if event.type not in ['all_raw_messages', 'ping', 'pong', 'pubmsg']:
            event_obj = models.Event.from_event(self.network, event)
            event_obj.save()

        if hasattr(self, "on_" + event.type):
            method = getattr(self, "on_" + event.type)
            method(connection, event)

    def _connect(self):
        """
        Establish a connection to the server at the front of the server_list.
        """
        server_obj: models.Server = self.network.servers.first()
        if server_obj.ssl:
            context = ssl.create_default_context()
            wrapper = functools.partial(context.wrap_socket, server_hostname=server_obj.hostname)
            connect_factory = irc.connection.Factory(wrapper=wrapper)
        else:
            connect_factory = irc.connection.Factory()

        try:
            self.connect(
                server_obj.hostname,
                server_obj.port,
                self.network.nickname,
                ircname=self.network.nickname,
                connect_factory=connect_factory,
            )
        except irc.client.ServerConnectionError as e:
            self.connection._handle_event(
                irc.client.Event("disconnect", self.connection.server, "", [str(e)])
            )

    def _get_channel(self, channel: str):
        channel_obj = self.channel_objs.get(channel)
        if not channel_obj:
            channel_obj, created = models.Channel.objects.get_or_create(network=self.network, name=channel,
                                                                        defaults={'auto_join': False})
            if created:
                logger.info(f'Created channel {channel}')
            self.channel_objs[channel] = channel_obj
        return channel_obj

    def _ping_server(self, *args):
        event_diff = datetime.datetime.now() - self._last_event
        if event_diff.total_seconds() > self.ping_timeout:
            logger.info(f'Pinging {self.server} to keep alive, last event was at {self._last_event.isoformat()}')
            self.connection.ping(self.server)
        pass

    def _set_connected(self):
        if not self.network.connected:
            self.network.connected = True
            self.network.save()

    def _set_disconnected(self):
        if self.network.connected:
            self.network.connected = False
            self.network.save()
            self.network.channels.update(joined=False)

    def join_channels(self, reconnect=False):
        channels = self.network.channels.filter(auto_join=True)
        if not reconnect:
            channels = channels.filter(joined=False)
        for channel in channels:
            logger.info(f'Joining {channel.name}')
            self.connection.join(channel.name, channel.key)

    def on_nicknameinuse(self, c: ServerConnection, e: Event):
        logger.warning(f'Nickname "{c.get_nickname()}" in use, changing to "{c.get_nickname()}_"')
        c.nick(c.get_nickname() + "_")

    def on_welcome(self, c: ServerConnection, e: Event):
        if self.network.nickserv_password:
            logger.info('Identifying to NickServ')
            c.privmsg('NickServ', f'identify {self.network.nickserv_password}')
        self.join_channels(True)

    def on_pubmsg(self, c: ServerConnection, e: Event):
        channel_obj = self.channel_objs.get(e.target)
        msg_obj = models.Message(channel=channel_obj,
                                 username=e.source.nick,
                                 message=e.arguments[0]
                                 )
        msg_obj.save()

    def on_invite(self, c: ServerConnection, e: Event):
        logger.info(f'Invited by {e.source} to {e.arguments[0]}')
        self._get_channel(e.arguments[0])
        c.join(e.arguments[0])

    def on_join(self, c: ServerConnection, e: Event):
        if e.source.nick == c.get_nickname():
            logger.info(f'{e.source.nick} joined {e.target}')
            channel_obj = self._get_channel(e.target)
            channel_obj.joined = True
            channel_obj.save()

    def on_disconnect(self, c: ServerConnection, e: Event):
        logger.info(f'Disconnected from {self.network.name}')
        self._set_disconnected()

    def on_yourhost(self, c: ServerConnection, e: Event):
        logger.info(e.arguments[0])
        self.server = e.source
        self._set_connected()
        self.reactor.scheduler.execute_every(self.ping_timeout, self._ping_server)
        self.reactor.scheduler.execute_every(300, self.join_channels)

    def on_badchannelkey(self, c: ServerConnection, e: Event):
        logger.error(f'{e.arguments[0]}: {e.arguments[1]}')
