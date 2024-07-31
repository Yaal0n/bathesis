from src.environment_configuration.StartConfigurationParser import StartConfigurationParser


class AggregationServerConfigurationParser(StartConfigurationParser):
    def get_encryption_key(self):
        return self.config_parser.get("DistributionServerDetails", "aggregation_server_key")
