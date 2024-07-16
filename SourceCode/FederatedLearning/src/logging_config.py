import logging
import logging.config


def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    logging.getLogger('DataDistributionServer').setLevel(logging.DEBUG)
    logging.getLogger('DistributionServerDataManager').setLevel(logging.DEBUG)

    logging.getLogger('Scraper').setLevel(logging.INFO)
    logging.getLogger('YFScraper').setLevel(logging.INFO)

    logging.getLogger('StartConfigurationParser').setLevel(logging.INFO)
    logging.getLogger('ScraperConfigurationParser').setLevel(logging.INFO)
    logging.getLogger('ClientConfigurationParser').setLevel(logging.INFO)

    logging.getLogger('DataSender').setLevel(logging.DEBUG)

    logging.getLogger('ClientCoordinator').setLevel(logging.DEBUG)
    logging.getLogger('FLClient').setLevel(logging.DEBUG)
    logging.getLogger('TrainingClient').setLevel(logging.DEBUG)
