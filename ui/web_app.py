from flask import Flask, render_template, request, jsonify, send_from_directory, Response
import os
import logging
from agents.product_comparison_agent import ProductComparisonAgent

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates'),
    static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static')
)

product_comparison_agent = ProductComparisonAgent()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/compare', methods=['POST'])
def compare():
    data = request.json

    if not data or 'url1' not in data or 'url2' not in data:
        return jsonify({'success': False, 'error': 'Missing product URLs'}), 200

    url1 = (data.get('url1') or '').strip()
    url2 = (data.get('url2') or '').strip()

    if not url1 or not url2:
        return jsonify({'success': False, 'error': 'Product URLs cannot be empty'}), 200

    try:
        result = product_comparison_agent.compare_products(url1, url2)
        if 'error' in result:
            # Keep status 200 so the browser console doesn't show a red 500; the UI will present the error details
            return jsonify({'success': False, **result}), 200
        return jsonify({'success': True, **result}), 200
    except Exception as e:
        logger.exception("Error comparing products")
        return jsonify({'success': False, 'error': f'Unexpected error: {str(e)}'}), 200

@app.route('/about')
def about():
    return render_template('about.html')

# Prevent 404 noise for favicon
@app.route('/favicon.ico')
def favicon():
    # Return empty 204 to avoid console 404
    return Response(status=204)

def run_web_app(host='0.0.0.0', port=5000, debug=False):
    app.run(host=host, port=port, debug=debug)