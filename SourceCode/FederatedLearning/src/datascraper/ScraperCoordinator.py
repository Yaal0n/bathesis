from src.datascraper.YFScraper import YFScraper

def main():
    yahoo_finance_scraper = YFScraper()

    yf_data = yahoo_finance_scraper.scrape_stock_data()
    yahoo_finance_scraper.send_stock_data_to_distribution_server(yf_data)

if __name__ == '__main__':
    main()