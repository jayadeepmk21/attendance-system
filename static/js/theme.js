// Apply dark mode on page load & back/forward navigation
function applyDarkMode() {
    const darkMode = localStorage.getItem("darkMode") === "true";

    if (darkMode) {
        document.body.classList.add("dark");
    } else {
        document.body.classList.remove("dark");
    }
}

// Normal page load
document.addEventListener("DOMContentLoaded", applyDarkMode);

// 🔥 Fix for browser back button (bfcache)
window.addEventListener("pageshow", applyDarkMode);

// Toggle called from settings page
function toggleDarkMode() {
    const isDark = localStorage.getItem("darkMode") === "true";

    if (isDark) {
        document.body.classList.remove("dark");
        localStorage.setItem("darkMode", "false");
    } else {
        document.body.classList.add("dark");
        localStorage.setItem("darkMode", "true");
    }
}
