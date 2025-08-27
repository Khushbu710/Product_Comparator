// Product Comparator JavaScript

document.addEventListener('DOMContentLoaded', function() {
    const comparisonForm = document.getElementById('comparison-form');
    const loadingSpinner = document.getElementById('loading');
    const resultsSection = document.getElementById('results-section');

    // Tiny inline SVG placeholder to avoid 404s
    const PLACEHOLDER_IMG =
        'data:image/svg+xml;utf8,' +
        encodeURIComponent(
            `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="250">
                <rect width="100%" height="100%" fill="#f0f0f0"/>
                <text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle"
                      font-family="Arial" font-size="18" fill="#888">No Image</text>
             </svg>`
        );

    comparisonForm.addEventListener('submit', function(event) {
        event.preventDefault();
        const url1 = document.getElementById('url1').value.trim();
        const url2 = document.getElementById('url2').value.trim();

        if (!url1 || !url2) {
            alert('Please enter both product URLs');
            return;
        }

        loadingSpinner.classList.remove('d-none');
        resultsSection.classList.add('d-none');

        fetch('/compare', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url1, url2 }),
        })
        .then(async (response) => {
            // Always try to parse JSON—even if status is not OK
            const text = await response.text();
            let data;
            try {
                data = JSON.parse(text);
            } catch (e) {
                throw new Error('Server returned non-JSON response');
            }
            return data;
        })
        .then((data) => {
            loadingSpinner.classList.add('d-none');

            if (!data.success) {
                const details = data.details ? JSON.stringify(data.details, null, 2) : 'No details';
                alert(`Comparison failed: ${data.error || 'Unknown error'}\n\nDetails:\n${details}`);
                return;
            }

            displayResults(data);
            resultsSection.classList.remove('d-none');
            resultsSection.scrollIntoView({ behavior: 'smooth' });
        })
        .catch((error) => {
            loadingSpinner.classList.add('d-none');
            alert('Error comparing products: ' + error.message);
        });
    });

    function displayResults(data) {
        displayProductInfo(data.products[0], '1');
        displayProductInfo(data.products[1], '2');

        // Update table headers with product names
        document.getElementById('table-product1-name').textContent =
            truncate(data.products[0].title, 20);
        document.getElementById('table-product2-name').textContent =
            truncate(data.products[1].title, 20);

        displayComparisonTable(data.comparison_table);
        displayProsCons(
            data.pros_cons.product1.pros,
            data.pros_cons.product1.cons,
            '1',
            data.products[0].title
        );
        displayProsCons(
            data.pros_cons.product2.pros,
            data.pros_cons.product2.cons,
            '2',
            data.products[1].title
        );
        displayRecommendation(data.recommendation);
        addWinnerBadge(data.recommendation.winner);
    }

    function displayProductInfo(product, index) {
        document.getElementById(`product${index}-title`).textContent = product.title || `Product ${index}`;
        document.getElementById(`product${index}-header`).textContent = product.brand || `Product ${index}`;

        const price = (typeof product.price === 'number' && !isNaN(product.price))
            ? product.price.toFixed(2) : 'N/A';
        const currency = product.currency || '';
        document.getElementById(`product${index}-price`).textContent = `${currency} ${price}`.trim();

        const linkEl = document.getElementById(`product${index}-link`);
        linkEl.href = product.url || '#';
        linkEl.target = '_blank';

        const imgEl = document.getElementById(`product${index}-image`);
        imgEl.src = product.image_url || PLACEHOLDER_IMG;

        const ratingElement = document.getElementById(`product${index}-rating`);
        ratingElement.innerHTML = generateStarRating(product.rating || 0);

        const ratingCountElement = document.getElementById(`product${index}-rating-count`);
        ratingCountElement.textContent = `(${product.rating_count || 0} ratings)`;
    }

    function truncate(text, len) {
        text = text || '';
        return text.length > len ? text.substring(0, len) + '...' : text;
    }

    function generateStarRating(rating) {
        const fullStars = Math.floor(rating);
        const halfStar = rating % 1 >= 0.5;
        const emptyStars = 5 - fullStars - (halfStar ? 1 : 0);

        let stars = '';
        for (let i = 0; i < fullStars; i++) stars += '<i class="fas fa-star text-warning"></i>';
        if (halfStar) stars += '<i class="fas fa-star-half-alt text-warning"></i>';
        for (let i = 0; i < emptyStars; i++) stars += '<i class="far fa-star text-warning"></i>';
        return stars;
    }

    function displayComparisonTable(comparisonData) {
        const tableBody = document.getElementById('comparison-table');
        tableBody.innerHTML = '';

        (comparisonData || []).forEach(row => {
            const tr = document.createElement('tr');

            const specCell = document.createElement('td');
            specCell.textContent = row.spec || '—';
            specCell.style.fontWeight = '500';
            tr.appendChild(specCell);

            const p1Cell = document.createElement('td');
            p1Cell.textContent = row.product1_value || 'Not specified';
            if (row.winner === 'product1') p1Cell.classList.add('table-winner');
            tr.appendChild(p1Cell);

            const p2Cell = document.createElement('td');
            p2Cell.textContent = row.product2_value || 'Not specified';
            if (row.winner === 'product2') p2Cell.classList.add('table-winner');
            tr.appendChild(p2Cell);

            const winnerCell = document.createElement('td');
            if (row.winner === 'product1') {
                winnerCell.innerHTML = '<i class="fas fa-check-circle text-success"></i> Product 1';
            } else if (row.winner === 'product2') {
                winnerCell.innerHTML = '<i class="fas fa-check-circle text-success"></i> Product 2';
            } else if (row.winner === 'equal') {
                winnerCell.innerHTML = '<i class="fas fa-equals text-primary"></i> Equal';
            } else {
                winnerCell.textContent = 'N/A';
            }
            tr.appendChild(winnerCell);

            tableBody.appendChild(tr);
        });
    }

    function displayProsCons(pros, cons, index, productName) {
        const shortName = truncate(productName, 30);
        document.getElementById(`pros-cons-product${index}-header`).textContent = `${shortName}: Pros & Cons`;

        const prosList = document.getElementById(`product${index}-pros`);
        prosList.innerHTML = '';
        if (pros && pros.length) {
            pros.forEach(pro => {
                const li = document.createElement('li');
                li.classList.add('list-group-item', 'pros-item');
                li.innerHTML = `<i class="fas fa-thumbs-up me-2"></i> ${pro}`;
                prosList.appendChild(li);
            });
        } else {
            prosList.innerHTML = '<li class="list-group-item">No specific pros mentioned in reviews.</li>';
        }

        const consList = document.getElementById(`product${index}-cons`);
        consList.innerHTML = '';
        if (cons && cons.length) {
            cons.forEach(con => {
                const li = document.createElement('li');
                li.classList.add('list-group-item', 'cons-item');
                li.innerHTML = `<i class="fas fa-thumbs-down me-2"></i> ${con}`;
                consList.appendChild(li);
            });
        } else {
            consList.innerHTML = '<li class="list-group-item">No specific cons mentioned in reviews.</li>';
        }
    }

    function displayRecommendation(rec) {
        const recommendationDiv = document.getElementById('recommendation');
        let content = '';

        if (!rec || !rec.winner) {
            content = `<div class="alert alert-info mb-0">
                <h5><i class="fas fa-info-circle me-2"></i> No recommendation available</h5>
                <p class="mb-0">We couldn't compute a reliable recommendation.</p>
            </div>`;
        } else if (rec.winner === 'equal') {
            content = `<div class="alert alert-info mb-0">
                <h5><i class="fas fa-balance-scale me-2"></i> It's a Tie!</h5>
                <p class="mb-0">${rec.reason || ''}</p>
            </div>`;
        } else {
            const winnerName = rec.winner === 'product1' ? rec.product1_name : rec.product2_name;
            const winnerScore = rec.winner === 'product1' ? rec.product1_score : rec.product2_score;
            const pct = Math.min(100, Math.max(0, (Number(winnerScore || 0) / 10) * 100));
            content = `<div class="alert alert-success mb-0">
                <h5><i class="fas fa-award me-2"></i> Winner: ${winnerName || ''}</h5>
                <p>${rec.reason || ''}</p>
                <div class="progress">
                    <div class="progress-bar bg-success" role="progressbar"
                        style="width: ${pct}%"
                        aria-valuenow="${winnerScore || 0}" aria-valuemin="0" aria-valuemax="10">
                        Score: ${winnerScore || 0}/10
                    </div>
                </div>
            </div>`;
        }
        recommendationDiv.innerHTML = content;
    }

    function addWinnerBadge(winner) {
        document.querySelectorAll('.winner-badge').forEach(badge => badge.remove());
        if (winner === 'product1' || winner === 'product2') {
            const idx = winner === 'product1' ? 1 : 2;
            const winnerCard = document.querySelector(`.col-md-6:nth-child(${idx}) .card`);
            if (!winnerCard) return;
            const badge = document.createElement('div');
            badge.className = 'winner-badge';
            badge.innerHTML = '<i class="fas fa-trophy"></i>';
            winnerCard.style.position = 'relative';
            winnerCard.appendChild(badge);
        }
    }
});