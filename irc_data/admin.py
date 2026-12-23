from django.contrib import admin
from irc_data import models


class ServerInline(admin.TabularInline):
    model = models.Server


class ChannelInline(admin.TabularInline):
    model = models.Channel
    readonly_fields = ['joined']


@admin.register(models.Network)
class NetworkAdmin(admin.ModelAdmin):
    list_display = ['name', 'connected']
    inlines = [ServerInline, ChannelInline]
    readonly_fields = ['connected']


@admin.register(models.Channel)
class ChannelAdmin(admin.ModelAdmin):
    list_display = ['network', 'name', 'joined']
    list_filter = ['network']


@admin.register(models.Server)
class ServerAdmin(admin.ModelAdmin):
    list_display = ['network', 'hostname']


@admin.register(models.Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['received', 'channel', 'message']
    list_filter = ['channel', 'received', 'channel__network']


@admin.register(models.Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['time', 'network', 'type', 'message']
    list_filter = ['network', 'type', 'time']
