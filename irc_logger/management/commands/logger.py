import logging
import sys

from django.core.management import BaseCommand

from irc_data import models
from irc_logger.client.logger_bot import LoggerBot

root = logging.getLogger()
root.setLevel(logging.INFO)

handler = logging.StreamHandler(sys.stdout)
# handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
root.addHandler(handler)


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('network', nargs='?', type=str)

    def handle(self, *args, **options):
        try:
            network = models.Network.objects.get(name=options['network'])
        except models.Network.DoesNotExist:
            root.error(f"No network with name {options['network']}")
            return

        logger = LoggerBot.create(network)
        try:
            logger.start()
        except KeyboardInterrupt:
            logger.die("")
