from src.environment_configuration.StartConfigurationParser import StartConfigurationParser


class DistributionServerConfigurationParser(StartConfigurationParser):
    def get_encryption_key(self):
        scraper_encryption_key = self.config_parser.get('DistributionServerDetails', 'scraper_distribution_key')
        client_encryption_key = self.config_parser.get('DistributionServerDetails', 'client_distribution_key')
        aggregation_encryption_key = self.config_parser.get('DistributionServerDetails', 'aggregation_server_key')
        return scraper_encryption_key, client_encryption_key, aggregation_encryption_key

