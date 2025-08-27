import os
import logging
import argparse
from dotenv import load_dotenv
from ui.web_app import run_web_app

# Load environment variables
load_dotenv()

# Configure logging
log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def main():
    """Main entry point for the application"""
    parser = argparse.ArgumentParser(description='Product Comparator Agent')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    # Ensure NLTK data is downloaded
    import nltk
    for resource in ['punkt', 'stopwords', 'vader_lexicon']:
        try:
            nltk.data.find(f'tokenizers/{resource}' if resource == 'punkt' 
                         else f'corpora/{resource}' if resource == 'stopwords'
                         else f'sentiment/{resource}')
        except LookupError:
            print(f"Downloading NLTK data: {resource}")
            nltk.download(resource)
    
    logger.info(f"Starting Product Comparator on {args.host}:{args.port}")
    
    try:
        # Run the web application
        run_web_app(host=args.host, port=args.port, debug=args.debug)
    except Exception as e:
        logger.exception(f"Error running application: {str(e)}")

if __name__ == '__main__':
    main()