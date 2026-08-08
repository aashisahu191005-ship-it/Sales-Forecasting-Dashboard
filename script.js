// ============================================================
// SALESFORECAST AI
// FRONTEND JAVASCRIPT
// ============================================================


const API_URL = "http://127.0.0.1:5000";


// Global chart object

let forecastChart = null;


// ============================================================
// GET FORECAST
// ============================================================

async function getForecast(itemId) {

    itemId = String(
        itemId || ""
    ).trim();


    if (!itemId) {

        alert(
            "Please enter an Item ID."
        );

        return;
    }


    const button =
        document.getElementById(
            "forecastBtn"
        );


    // Loading

    if (button) {

        button.disabled = true;

        button.innerHTML =
            '<i class="fa-solid fa-spinner fa-spin"></i> Generating...';
    }


    try {

        console.log(
            "Sending Item ID:",
            itemId
        );


        const response = await fetch(

            `${API_URL}/forecast/${encodeURIComponent(itemId)}`,

            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                }
            }

        );


        console.log(
            "Response Status:",
            response.status
        );


        const data =
            await response.json();


        console.log(
            "Forecast Response:",
            data
        );


        if (!response.ok) {

            throw new Error(
                data.error ||
                "Forecast failed"
            );
        }


        // ====================================================
        // KPI 1
        // ====================================================

        document.getElementById(
            "totalRevenue"
        ).textContent =
            formatCurrency(
                data.total_revenue
            );


        // ====================================================
        // KPI 2
        // ====================================================

        document.getElementById(
            "monthlySales"
        ).textContent =
            formatCurrency(
                data.monthly_sales
            );


        // ====================================================
        // KPI 3
        // ====================================================

        document.getElementById(
            "forecastRevenue"
        ).textContent =
            formatCurrency(
                data.forecast_revenue
            );


        // ====================================================
        // KPI 4
        // ====================================================

        const growth =
            Number(
                data.growth_rate || 0
            );


        document.getElementById(
            "growthRate"
        ).textContent =

            `${growth >= 0 ? "+" : ""}${growth.toFixed(2)}%`;


        // ====================================================
        // KPI 5
        // ====================================================

        document.getElementById(
            "totalOrders"
        ).textContent =

            Number(
                data.total_orders || 0
            ).toLocaleString();


        // ====================================================
        // KPI 6
        // ====================================================

        const marginElement =
            document.getElementById(
                "profitMargin"
            );


        if (
            data.profit_margin !== null &&
            data.profit_margin !== undefined
        ) {

            marginElement.textContent =

                `${Number(
                    data.profit_margin
                ).toFixed(2)}%`;

        } else {

            marginElement.textContent =
                "N/A";
        }


        // ====================================================
        // STATUS
        // ====================================================

        updateStatus(
            "revenueStatus"
        );

        updateStatus(
            "salesStatus"
        );

        updateStatus(
            "growthStatus"
        );

        updateStatus(
            "ordersStatus"
        );

        updateStatus(
            "marginStatus"
        );


        // ====================================================
        // FORECAST SECTION
        // ====================================================

        updateForecastSection(
            data
        );


        // ====================================================
        // ANALYSIS SECTION
        // ====================================================

        updateAnalysisSection(
            data
        );


        // ====================================================
        // CREATE GRAPH
        // ====================================================

        createForecastChart(
            data
        );


        console.log(
            "Forecast successfully displayed."
        );

    }


    catch (error) {

        console.error(
            "Forecast Error:",
            error
        );


        alert(
            "Forecast failed.\n\n" +
            error.message
        );

    }


    finally {

        if (button) {

            button.disabled = false;

            button.innerHTML =
                '<i class="fa-solid fa-wand-magic-sparkles"></i> Generate AI Forecast';
        }

    }

}


// ============================================================
// FORMAT CURRENCY
// ============================================================

function formatCurrency(value) {

    if (
        value === null ||
        value === undefined ||
        value === ""
    ) {

        return "--";
    }


    const number =
        Number(value);


    if (isNaN(number)) {

        return "--";
    }


    return "$" +
        number.toLocaleString(
            "en-US",
            {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            }
        );
}


// ============================================================
// STATUS BADGE
// ============================================================

function updateStatus(id) {

    const element =
        document.getElementById(id);


    if (element) {

        element.textContent =
            "AI Ready";

        element.className =
            "badge green";
    }
}


// ============================================================
// UPDATE FORECAST SECTION
// ============================================================

function updateForecastSection(data) {

    const container =
        document.getElementById(
            "forecastContainer"
        );


    if (!container) {
        return;
    }


    container.innerHTML = `

        <i class="fa-solid fa-chart-line"></i>

        <h2>
            AI Revenue Forecast
        </h2>

        <p>
            Forecast generated for

            <strong>
                ${escapeHtml(
                    data.item_id
                )}
            </strong>
        </p>

        <h3 class="forecast-value">

            ${formatCurrency(
                data.forecast_revenue
            )}

        </h3>

        <p class="prediction-path">

            Prediction Path:

            <strong>
                ${String(
                    data.path || ""
                ).toUpperCase()}
            </strong>

        </p>

        <div class="chart-wrapper">

            <canvas
                id="forecastChart"
            ></canvas>

        </div>

    `;
}


// ============================================================
// UPDATE ANALYSIS
// ============================================================

function updateAnalysisSection(data) {

    const container =
        document.getElementById(
            "analysisContainer"
        );


    if (!container) {
        return;
    }


    const growth =
        Number(
            data.growth_rate || 0
        );


    container.innerHTML = `

        <i class="fa-solid fa-brain"></i>

        <h2>
            AI Forecast Analysis
        </h2>

        <p>
            AI analysis generated for

            <strong>
                ${escapeHtml(
                    data.item_id
                )}
            </strong>
        </p>


        <div class="analysis-details">

            <p>

                <strong>
                    Forecast Revenue:
                </strong>

                ${formatCurrency(
                    data.forecast_revenue
                )}

            </p>


            <p>

                <strong>
                    Revenue Growth:
                </strong>

                ${growth >= 0 ? "+" : ""}
                ${growth.toFixed(2)}%

            </p>


            <p>

                <strong>
                    Prediction Path:
                </strong>

                ${String(
                    data.path || ""
                ).toUpperCase()}

            </p>


            <p>

                <strong>
                    Total Orders:
                </strong>

                ${Number(
                    data.total_orders || 0
                ).toLocaleString()}

            </p>


            <p>

                <strong>
                    Monthly Sales:
                </strong>

                ${formatCurrency(
                    data.monthly_sales
                )}

            </p>


            <p>

                <strong>
                    Profit Margin:
                </strong>

                ${
                    data.profit_margin !== null &&
                    data.profit_margin !== undefined
                    ?
                    Number(
                        data.profit_margin
                    ).toFixed(2) + "%"
                    :
                    "N/A"
                }

            </p>

        </div>

    `;
}


// ============================================================
// CREATE FORECAST CHART
// ============================================================

function createForecastChart(data) {

    const canvas =
        document.getElementById(
            "forecastChart"
        );


    if (!canvas) {

        console.error(
            "Forecast chart canvas not found."
        );

        return;
    }


    // Destroy previous chart

    if (forecastChart) {

        forecastChart.destroy();

        forecastChart = null;
    }


    const historyDates =
        Array.isArray(
            data.history_dates
        )
        ? data.history_dates
        : [];


    const historySales =
        Array.isArray(
            data.history_sales
        )
        ? data.history_sales
        : [];


    if (
        historyDates.length === 0 ||
        historySales.length === 0
    ) {

        console.warn(
            "No historical data available for chart."
        );

        return;
    }


    // --------------------------------------------------------
    // LABELS
    // --------------------------------------------------------

    const labels =
        [...historyDates];


    // --------------------------------------------------------
    // HISTORICAL DATA
    // --------------------------------------------------------

    const historicalData =
        historySales.map(
            value => Number(value)
        );


    // --------------------------------------------------------
    // FORECAST DATA
    // --------------------------------------------------------

    const forecastData =
        new Array(
            historySales.length
        ).fill(null);


    forecastData[
        forecastData.length - 1
    ] =
        Number(
            data.forecast_revenue ||
            data.predicted_sales ||
            0
        );


    // --------------------------------------------------------
    // CREATE CHART
    // --------------------------------------------------------

    forecastChart =
        new Chart(
            canvas,
            {

                type: "line",


                data: {

                    labels: labels,


                    datasets: [

                        {

                            label:
                                "Historical Sales",

                            data:
                                historicalData,

                            borderWidth: 3,

                            tension: 0.35,

                            pointRadius: 4,

                            fill: false

                        },


                        {

                            label:
                                "AI Forecast",

                            data:
                                forecastData,

                            borderWidth: 3,

                            borderDash: [
                                7,
                                7
                            ],

                            tension: 0.35,

                            pointRadius: 6,

                            fill: false

                        }

                    ]

                },


                options: {

                    responsive: true,

                    maintainAspectRatio: false,


                    interaction: {

                        intersect: false,

                        mode: "index"

                    },


                    plugins: {

                        legend: {

                            display: true,

                            position: "top"

                        },

                        tooltip: {

                            enabled: true

                        }

                    },


                    scales: {

                        x: {

                            title: {

                                display: true,

                                text: "Date"

                            }

                        },


                        y: {

                            beginAtZero: true,

                            title: {

                                display: true,

                                text: "Revenue"

                            },

                            ticks: {

                                callback:
                                    function(value) {

                                        return "$" +
                                            Number(
                                                value
                                            ).toLocaleString();

                                    }

                            }

                        }

                    }

                }

            }
        );
}


// ============================================================
// ESCAPE HTML
// ============================================================

function escapeHtml(value) {

    return String(value)

        .replace(
            /&/g,
            "&amp;"
        )

        .replace(
            /</g,
            "&lt;"
        )

        .replace(
            />/g,
            "&gt;"
        )

        .replace(
            /"/g,
            "&quot;"
        )

        .replace(
            /'/g,
            "&#039;"
        );
}


// ============================================================
// ENTER KEY SUPPORT
// ============================================================

document.addEventListener(
    "DOMContentLoaded",
    function() {

        const input =
            document.getElementById(
                "itemIdInput"
            );


        if (input) {

            input.addEventListener(
                "keydown",
                function(event) {

                    if (
                        event.key === "Enter"
                    ) {

                        getForecast(
                            input.value
                        );

                    }

                }
            );

        }

    }
);