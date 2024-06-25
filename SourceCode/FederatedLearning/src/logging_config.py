import logging
import logging.config

def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    logging.getLogger('DataSender').setLevel(logging.DEBUG)
    logging.getLogger('YFScraper').setLevel(logging.INFO)
    logging.getLogger('DataDistributionServer').setLevel(logging.DEBUG)
    logging.getLogger('Scraper').setLevel(logging.INFO)
    logging.getLogger('DistributionServerDataManager').setLevel(logging.DEBUG)