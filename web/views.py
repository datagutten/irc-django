from django.shortcuts import render

from irc_data import models


def show_messages(request, channel):
    messages = models.Message.objects.filter(channel_id=channel)
    channel = models.Channel.objects.get(id=channel)
    return render(request, 'messages.html', {'messages': messages, 'channel': channel})


def show_network(request, network: str):
    network_obj = models.Network.objects.get(name=network)
    return render(request, 'network.html', {'network': network_obj, 'title': network_obj.name})


def show_networks(request):
    networks = models.Network.objects.all()
    return render(request, 'networks.html', {'networks': networks})
