
        (function() {
            const c = localStorage.getItem('sidebarCollapsed') === 'true';
            if (c) document.documentElement.classList.add('sidebar-collapsed');
        })();
    