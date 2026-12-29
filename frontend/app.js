/* Client-side dashboard: all charts are calculated from the generated JSON snapshot. */
"use strict";

const DATA_URL = "data/dashboard_data.json";
const chartInstances = {};
const money = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const lightPalette = ["#f47b20", "#17324d", "#4aa987", "#7e70c8", "#54a6d7", "#e5b646", "#dd6e6e", "#70a1a8"];
const darkPalette = ["#ff9a4b", "#6b89a9", "#64c39a", "#a38ae8", "#70b9ed", "#e5c15d", "#ed8585", "#82b8be"];
const restaurantColors = {
  light: ["#f47b20", "#3b82f6", "#16a34a", "#8b5cf6", "#eab308", "#ec4899", "#06b6d4", "#ef4444", "#84cc16", "#6366f1"],
  dark: ["#ff9a4b", "#60a5fa", "#4ade80", "#a78bfa", "#facc15", "#f472b6", "#22d3ee", "#fb7185", "#a3e635", "#818cf8"],
};
let allOrders = [];

const byId = (id) => document.getElementById(id);
const isCompleted = (row) => row.order_status === "Delivered" || row.order_status === "Delayed";
const isDarkTheme = () => document.documentElement.dataset.theme === "dark";

function applyTheme(theme, persist = true) {
  document.documentElement.dataset.theme = theme;
  const button = byId("theme-toggle");
  const dark = theme === "dark";
  button.setAttribute("aria-pressed", String(dark));
  button.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
  button.querySelector(".theme-icon").textContent = dark ? "☀" : "☾";
  button.querySelector(".theme-label").textContent = dark ? "Light mode" : "Dark mode";
  if (persist) {
    try {
      localStorage.setItem("mealdash-theme", theme);
    } catch {
      // Theme changes still apply for this page when storage is unavailable.
    }
  }
  if (allOrders.length) renderDashboard(getFilteredOrders());
}

function fillSelect(id, values) {
  const select = byId(id);
  values.forEach((value) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = value;
    select.appendChild(option);
  });
}

function getFilteredOrders() {
  const city = byId("city-filter").value;
  const restaurant = byId("restaurant-filter").value;
  const category = byId("category-filter").value;
  const status = byId("status-filter").value;
  const from = byId("date-from").value;
  const to = byId("date-to").value;
  return allOrders.filter((row) =>
    (!city || row.city === city) &&
    (!restaurant || row.restaurant_name === restaurant) &&
    (!category || row.food_category === category) &&
    (!status || row.order_status === status) &&
    (!from || row.order_date >= from) &&
    (!to || row.order_date <= to)
  );
}

function aggregate(rows, key, valueFn = () => 1, predicate = () => true) {
  const totals = new Map();
  rows.filter(predicate).forEach((row) => {
    const label = row[key] || "Unknown";
    totals.set(label, (totals.get(label) || 0) + valueFn(row));
  });
  return [...totals.entries()].sort((a, b) => b[1] - a[1]);
}

function makeChart(id, type, labels, values, options = {}) {
  if (chartInstances[id]) chartInstances[id].destroy();
  const ctx = byId(id);
  const styles = getComputedStyle(document.documentElement);
  const textColor = styles.getPropertyValue("--chart-text").trim();
  const gridColor = styles.getPropertyValue("--chart-grid").trim();
  const navyColor = styles.getPropertyValue("--chart-navy").trim();
  const revenueColor = styles.getPropertyValue("--chart-revenue").trim();
  const colors = options.colors === "navy"
    ? navyColor
    : options.colors || (type === "line" ? "#f47b20" : isDarkTheme() ? darkPalette : lightPalette);
  chartInstances[id] = new Chart(ctx, {
    type,
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: type === "line" ? (isDarkTheme() ? "rgba(131, 208, 255, 0.16)" : "rgba(96, 165, 250, 0.18)") : colors,
        borderColor: type === "line" ? revenueColor : undefined,
        borderWidth: type === "line" ? 2 : 0,
        borderRadius: type === "bar" ? 4 : 0,
        fill: type === "line",
        tension: 0.35,
        pointRadius: type === "line" ? 2 : 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: options.horizontal ? "y" : "x",
      plugins: {
        legend: { display: type === "doughnut", position: "bottom", labels: { color: textColor, usePointStyle: true, boxWidth: 7, font: { size: 9 } } },
        tooltip: { callbacks: { label: (item) => `${item.label}: ${options.currency ? `₹${money.format(item.raw)}` : item.raw}` } },
      },
      scales: type === "doughnut" ? {} : {
        x: { grid: { display: false }, ticks: { color: textColor, font: { size: 8 }, maxRotation: options.horizontal ? 0 : 35 } },
        y: { beginAtZero: true, grid: { color: gridColor }, ticks: { color: textColor, font: { size: 8 } } },
      },
    },
  });
}

function renderDashboard(rows) {
  const completed = rows.filter(isCompleted);
  const cancelled = rows.filter((row) => row.order_status === "Cancelled");
  const ratings = rows.filter((row) => Number.isFinite(row.rating));
  const durations = completed.map((row) => row.delivery_time_minutes).filter(Number.isFinite);
  const revenue = completed.reduce((total, row) => total + row.order_amount, 0);
  const average = (values) => values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null;

  byId("kpi-orders").textContent = money.format(rows.length);
  byId("kpi-revenue").textContent = `₹${money.format(revenue)}`;
  byId("kpi-aov").textContent = completed.length ? `₹${money.format(revenue / completed.length)}` : "—";
  byId("kpi-delivery").textContent = average(durations) === null ? "—" : `${average(durations).toFixed(1)} min`;
  byId("kpi-cancel").textContent = rows.length ? `${(cancelled.length / rows.length * 100).toFixed(1)}%` : "—";
  byId("kpi-rating").textContent = average(ratings.map((row) => row.rating)) === null ? "—" : `${average(ratings.map((row) => row.rating)).toFixed(2)} / 5`;

  const monthly = aggregate(completed, "month", (row) => row.order_amount);
  const months = Array.from({ length: 12 }, (_, i) => `2025-${String(i + 1).padStart(2, "0")}`);
  const revenueByMonth = new Map(monthly);
  makeChart("monthly-chart", "line", months, months.map((month) => revenueByMonth.get(month) || 0), { currency: true });
  const category = aggregate(rows, "food_category");
  makeChart("category-chart", "bar", category.map((x) => x[0]), category.map((x) => x[1]), {
    horizontal: true,
    colors: restaurantColors[isDarkTheme() ? "dark" : "light"].slice(0, category.length),
  });
  const restaurants = aggregate(completed, "restaurant_name", (row) => row.order_amount).slice(0, 10);
  makeChart("restaurant-chart", "bar", restaurants.map((x) => x[0]), restaurants.map((x) => x[1]), {
    horizontal: true,
    currency: true,
    colors: restaurantColors[isDarkTheme() ? "dark" : "light"].slice(0, restaurants.length),
  });
  const cities = aggregate(completed, "city", (row) => row.order_amount);
  makeChart("city-chart", "bar", cities.map((x) => x[0]), cities.map((x) => x[1]), {
    horizontal: true,
    currency: true,
    colors: restaurantColors[isDarkTheme() ? "dark" : "light"].slice(0, cities.length),
  });
  const payments = aggregate(rows, "payment_method");
  makeChart("payment-chart", "doughnut", payments.map((x) => x[0]), payments.map((x) => x[1]));
  const buckets = ["≤20", "21–30", "31–40", "41–50", "51+"];
  const bucketValues = [0, 0, 0, 0, 0];
  durations.forEach((minutes) => {
    const index = minutes <= 20 ? 0 : minutes <= 30 ? 1 : minutes <= 40 ? 2 : minutes <= 50 ? 3 : 4;
    bucketValues[index] += 1;
  });
  makeChart("delivery-chart", "bar", buckets, bucketValues, { colors: "#54a6d7" });
  const ratingValues = [1, 2, 3, 4, 5].map((rating) => ratings.filter((row) => row.rating === rating).length);
  makeChart("rating-chart", "bar", ["1 star", "2 stars", "3 stars", "4 stars", "5 stars"], ratingValues, { colors: "#e5b646" });
}

function showLoadError(message) {
  const element = byId("load-message");
  element.hidden = false;
  element.textContent = message;
}

async function startDashboard() {
  applyTheme(isDarkTheme() ? "dark" : "light", false);
  byId("theme-toggle").addEventListener("click", () => {
    applyTheme(isDarkTheme() ? "light" : "dark");
  });
  try {
    const response = await fetch(DATA_URL);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const payload = await response.json();
    if (!payload.synthetic || !Array.isArray(payload.records)) throw new Error("The dashboard data file has an unexpected format.");
    allOrders = payload.records.map((row) => ({
      ...row,
      order_amount: Number(row.order_amount),
      delivery_time_minutes: row.delivery_time_minutes === null ? NaN : Number(row.delivery_time_minutes),
      rating: row.rating === null ? NaN : Number(row.rating),
    }));
    fillSelect("city-filter", payload.cities);
    fillSelect("restaurant-filter", payload.restaurants);
    fillSelect("category-filter", payload.categories);
    fillSelect("status-filter", payload.statuses);
    ["city-filter", "restaurant-filter", "category-filter", "status-filter", "date-from", "date-to"]
      .forEach((id) => byId(id).addEventListener("change", () => renderDashboard(getFilteredOrders())));
    byId("reset-filters").addEventListener("click", () => {
      ["city-filter", "restaurant-filter", "category-filter", "status-filter"].forEach((id) => { byId(id).value = ""; });
      byId("date-from").value = "2025-01-01";
      byId("date-to").value = "2025-12-31";
      renderDashboard(allOrders);
    });
    renderDashboard(allOrders);
  } catch (error) {
    showLoadError(`Dashboard data could not be loaded (${error.message}). Run the Python analysis first and open this folder through a local web server. See README.md for instructions.`);
  }
}

document.addEventListener("DOMContentLoaded", startDashboard);
