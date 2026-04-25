/**
 * app.js - S.I.V.A. Global Logic
 * Handles sidebar active states, table filtering, and mock camera functionality.
 */

document.addEventListener('DOMContentLoaded', () => {
    initSidebar();
    initTableFilters();
    initCameraToggle();
});

/**
 * Marks the current page's link in the sidebar as active.
 */
function initSidebar() {
    const currentPath = window.location.pathname.split('/').pop() || 'admin.html';
    const navLinks = document.querySelectorAll('.sidebar-nav-link');
    
    navLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href === currentPath) {
            // Active state classes
            link.classList.add('bg-blue-600', 'bg-opacity-20', 'text-blue-400', 'border-r-2', 'border-blue-500');
            link.classList.remove('text-slate-400', 'hover:bg-slate-800', 'hover:text-slate-200');
        }
    });

    // Handle logout
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            window.location.href = 'login.html';
        });
    }
}

/**
 * Initializes table filtering logic if filter elements exist.
 */
function initTableFilters() {
    const searchInput = document.getElementById('search-input');
    const typeFilter = document.getElementById('type-filter');
    const tableRows = document.querySelectorAll('.data-row');

    if (!searchInput || !tableRows.length) return;

    const filterTable = () => {
        const searchTerm = searchInput.value.toLowerCase();
        const typeValue = typeFilter ? typeFilter.value.toLowerCase() : 'all';

        tableRows.forEach(row => {
            const name = row.dataset.name ? row.dataset.name.toLowerCase() : '';
            const house = row.dataset.house ? row.dataset.house.toLowerCase() : '';
            const type = row.dataset.type ? row.dataset.type.toLowerCase() : '';

            const matchesSearch = name.includes(searchTerm) || house.includes(searchTerm);
            const matchesType = typeValue === 'all' || type === typeValue;

            if (matchesSearch && matchesType) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
    };

    searchInput.addEventListener('input', filterTable);
    if (typeFilter) typeFilter.addEventListener('change', filterTable);
}

/**
 * Initializes mock camera toggle logic for monitor or registration pages.
 */
function initCameraToggle() {
    const cameraToggleBtn = document.getElementById('camera-toggle');
    const cameraStatus = document.getElementById('camera-status');
    const liveIndicator = document.getElementById('live-indicator');
    const videoStream = document.getElementById('video-stream'); // Represented by an image/div in mock

    if (!cameraToggleBtn) return;

    let isCameraOn = true; // Assume on by default if button exists

    cameraToggleBtn.addEventListener('click', () => {
        isCameraOn = !isCameraOn;
        
        if (isCameraOn) {
            cameraToggleBtn.innerHTML = '<i class="fa-solid fa-video-slash mr-2"></i> Apagar Cámara';
            cameraToggleBtn.classList.replace('bg-green-600', 'bg-red-600');
            cameraToggleBtn.classList.replace('hover:bg-green-700', 'hover:bg-red-700');
            
            if (cameraStatus) cameraStatus.textContent = 'Estado: Activa';
            if (liveIndicator) liveIndicator.classList.remove('hidden');
            if (videoStream) videoStream.style.opacity = '1';
        } else {
            cameraToggleBtn.innerHTML = '<i class="fa-solid fa-video mr-2"></i> Encender Cámara';
            cameraToggleBtn.classList.replace('bg-red-600', 'bg-green-600');
            cameraToggleBtn.classList.replace('hover:bg-red-700', 'hover:bg-green-700');
            
            if (cameraStatus) cameraStatus.textContent = 'Estado: Inactiva';
            if (liveIndicator) liveIndicator.classList.add('hidden');
            if (videoStream) videoStream.style.opacity = '0.3';
        }
    });
}
