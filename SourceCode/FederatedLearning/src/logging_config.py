import logging
import logging.config


def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    logging.getLogger('DataDistributionServer').setLevel(logging.INFO)
    logging.getLogger('DistributionServerDataManager').setLevel(logging.DEBUG)

    logging.getLogger('Scraper').setLevel(logging.DEBUG)
    logging.getLogger('ScraperCoordinator').setLevel(logging.DEBUG)
    logging.getLogger('YFScraper').setLevel(logging.DEBUG)

    logging.getLogger('DockerComposeGenerator').setLevel(logging.INFO)

    logging.getLogger('StartConfigurationParser').setLevel(logging.INFO)
    logging.getLogger('ScraperConfigurationParser').setLevel(logging.INFO)
    logging.getLogger('ClientConfigurationParser').setLevel(logging.INFO)

    logging.getLogger('DataSender').setLevel(logging.DEBUG)

    logging.getLogger('CentralizedMLClient').setLevel(logging.DEBUG)
    logging.getLogger('FLClient').setLevel(logging.DEBUG)
    logging.getLogger('ClientDatabaseHandler').setLevel(logging.INFO)
    logging.getLogger('TrainingClient').setLevel(logging.DEBUG)

    logging.getLogger('AggregationServer').setLevel(logging.DEBUG)
    logging.getLogger('ModelManager').setLevel(logging.DEBUG)

    logging.getLogger('LinearRegressionModel').setLevel(logging.DEBUG)
    logging.getLogger('LinearRegPreprocessor').setLevel(logging.DEBUG)
    logging.getLogger('PreProcessor').setLevel(logging.DEBUG)

    logging.getLogger('LSTMModel').setLevel(logging.DEBUG)
    logging.getLogger('LSTMPreProcessor').setLevel(logging.DEBUG)
    logging.getLogger('MLModel').setLevel(logging.DEBUG)