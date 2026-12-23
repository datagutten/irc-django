import logging
import sys

from django.core.management import BaseCommand

from irc_data import models
from irc_logger.client.logger_bot import LoggerBot
import asyncio

root = logging.getLogger()
root.setLevel(logging.INFO)

handler = logging.StreamHandler(sys.stdout)
handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
root.addHandler(handler)


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('network', nargs='+', type=str)

    async def run_logger(self, network_name: str):
        network = models.Network.objects.get(name=network_name)
        logger = LoggerBot.create(network)
        try:
            logger.start()
        except KeyboardInterrupt:
            logger.die("")
        pass

    async def main(self, network_names: str):
        for network_name in network_names:
            try:
                await asyncio.to_thread(self.run_logger(network_name))
            except models.Network.DoesNotExist:
                root.error(f"No network with name {network_name}")
                continue
        pass

    def handle(self, *args, **options):
        asyncio.run(self.main(options['network']))
