document.addEventListener('DOMContentLoaded', function () {
    // 1. CODUL QR ACTUALIZARE 20sec
    const qrImage = document.querySelector('.qr-img');
    const linkText = document.querySelector('.direct-link a');

    if (qrImage) {
        setInterval(function () {
            fetch('/api/refresh_qr')
                .then(res => res.json())
                .then(data => {
                    if (data.nou_qr) {
                        qrImage.src = "data:image/png;base64," + data.nou_qr;
                        if (linkText) {
                            linkText.href = data.nou_link;
                            linkText.innerText = data.nou_link;
                        }
                    }
                });
        }, 20000);
    }

    // 2. GRAFICUL (CHART.JS) - Optimizat pentru actualizare "Smooth"
    let graficMeu = null;

    function incarcaStatistici() {
        fetch('/api/statistici')
            .then(res => res.json())
            .then(date => {
                const ctx = document.getElementById('graficPrezente');
                if (!ctx) return;

                if (graficMeu) {
                    // Dacă graficul există deja, doar îi injectăm datele noi și dăm update
                    // Astfel evităm să se șteargă și să refacă animația enervant la fiecare 3 secunde
                    graficMeu.data.labels = date.etichete;
                    graficMeu.data.datasets[0].data = date.valori;
                    graficMeu.update();
                } else {
                    // Dacă graficul nu există (prima încărcare), îl desenăm
                    graficMeu = new Chart(ctx, {
                        type: 'line',
                        data: {
                            labels: date.etichete,
                            datasets: [{
                                label: 'Studenți Prezenți',
                                data: date.valori,
                                borderColor: '#6366f1',
                                backgroundColor: 'rgba(99, 102, 241, 0.2)',
                                borderWidth: 2,
                                pointBackgroundColor: '#6366f1',
                                pointBorderColor: '#ffffff',
                                pointBorderWidth: 2,
                                pointRadius: 5,
                                fill: true,
                                tension: 0.4
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: { legend: { display: false } },
                            scales: {
                                y: { beginAtZero: true, ticks: { stepSize: 1 } },
                                x: { grid: { display: false } }
                            }
                        }
                    });
                }
            });
    }

    // Încărcăm graficul imediat cum intrăm pe pagină
    incarcaStatistici();

    // 3. ACTUALIZARE LIVE TOTALĂ (la fiecare 3 secunde)
    setInterval(function () {
        
        // --- NOU: Actualizăm și graficul live! ---
        incarcaStatistici();

        // Actualizăm restul statisticilor și tabelul
        fetch('/api/prezente')
            .then(res => res.json())
            .then(date_noi => {
                // Actualizare Cifră Total
                const contor = document.getElementById('contor-prezenti');
                if (contor) contor.innerText = date_noi.length;

                // Actualizare Trend
                const trendCard = document.getElementById('trend-card');
                const trendValoare = document.getElementById('trend-valoare');
                
                if (trendCard && trendValoare) {
                    const anterioare = parseInt(trendCard.getAttribute('data-anterioare')) || 0;
                    const trend = date_noi.length - anterioare;
                    
                    if (trend > 0) {
                        trendValoare.innerHTML = `<span style="color: #6366f1;">⬆️ +${trend}</span>`;
                    } else if (trend < 0) {
                        trendValoare.innerHTML = `<span style="color: #e53e3e;">⬇️ ${trend}</span>`;
                    } else {
                        trendValoare.innerHTML = `<span style="color: #6c757d;">➖</span>`;
                    }
                }

                // Actualizare Tabel Studenți
                const tabel = document.getElementById('corp-tabel');
                if (!tabel) return;

                tabel.innerHTML = '';
                if (date_noi.length === 0) {
                    tabel.innerHTML = '<tr><td colspan="2" class="tabel-gol">Nicio prezență înregistrată încă.</td></tr>';
                } else {
                    date_noi.forEach(p => {
                        tabel.innerHTML += `<tr><td>${p.nume}</td><td>${p.ora}</td></tr>`;
                    });
                }
            });
    }, 3000); // Se execută la fiecare 3 secunde
});