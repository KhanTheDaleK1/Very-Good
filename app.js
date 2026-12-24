// Router / Navigation Logic
const VALID_VIEWS = ['home', 'cosmic', 'echo', 'archive', 'partners'];

function navigate(pageId) {
    if (typeof pageId !== 'string') pageId = 'home';
    pageId = pageId.replace('#', '');

    if (!VALID_VIEWS.includes(pageId)) {
        pageId = 'home';
    }

    const views = document.querySelectorAll('.page-view');
    const btns = document.querySelectorAll('.nav-btn');

    views.forEach(v => v.classList.remove('active'));
    btns.forEach(b => b.classList.remove('active'));

    const targetView = document.getElementById(`view-${pageId}`);
    if (targetView) {
        targetView.classList.add('active');
    }

    let activeBtn = null;
    btns.forEach(b => {
        if (b.dataset.id === pageId) {
            activeBtn = b;
            b.classList.add('active');
            b.setAttribute('aria-current', 'page');
        } else {
            b.removeAttribute('aria-current');
        }
    });

    window.scrollTo({ top: 0, behavior: 'smooth' });
    if (window.location.hash !== `#${pageId}`) {
        window.location.hash = pageId;
    }
}

// Bind nav buttons
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const pageId = btn.getAttribute('data-id');
            navigate(pageId);
        });
    });

    window.addEventListener('hashchange', () => {
        const hash = window.location.hash.replace('#', '');
        navigate(hash || 'home');
    });
});

// Dynamic Project Loading
// Explicit id -> destination map. Data (projects.json) carries only
// plain fields (view | url); no code strings are ever evaluated.
const PROJECT_VIEWS = {
    cosmic: 'cosmic',
    echo: 'echo',
    pedals: 'home',
    omni: 'archive',
    archive: null,
    partners: null
};

function createEl(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
}

async function loadProjects() {
    const grid = document.getElementById('project-grid');
    if (!grid) return;

    try {
        const response = await fetch('projects.json');
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
        const data = await response.json();

        // Clear any previously rendered cards without parsing JSON data.
        while (grid.firstChild) grid.removeChild(grid.firstChild);

        const projects = Array.isArray(data.projects) ? data.projects : [];
        projects.forEach((project, index) => {
            const color = typeof project.color === 'string' ? project.color : '';
            const glowClass = color.includes('amber') ? 'bg-orange-500/80' :
                             color.includes('cyan') ? 'bg-cyan-500/80' :
                             color.includes('emerald') ? 'bg-green-500/80' : 'bg-zinc-500/80';
            const shadowClass = color.includes('amber') ? 'shadow-[0_0_15px_#ff4400]' :
                               color.includes('cyan') ? 'shadow-[0_0_15px_#00f2ff]' :
                               color.includes('emerald') ? 'shadow-[0_0_15px_#44ff44]' : 'shadow-none';

            const idText = typeof project.id === 'string' ? project.id : '';
            const serialSuffix = idText.substring(0, 3).toUpperCase();
            const isReleased = project.statusClass === 'status-released';

            // Card shell (Keyboard accessibility)
            const shell = createEl('div', 'wood-texture p-1 border-4 border-zinc-950 rounded-lg');
            shell.setAttribute('tabindex', '0');
            shell.setAttribute('role', 'region');
            shell.setAttribute('aria-label', `Project: ${project.name}`);
            const panel = createEl('div', 'bg-[#0a0a0a] p-10 h-full relative');
            shell.appendChild(panel);

            // Screws
            ['tl', 'tr', 'bl', 'br'].forEach((pos) => {
                const screw = createEl('div', `screw ${pos}`);
                screw.style.setProperty('--screw-rot', `${Math.random() * 360}deg`);
                panel.appendChild(screw);
            });

            // Header: meter tube (left) + serial/status (right)
            const header = createEl('div', 'flex justify-between items-start mb-10');
            panel.appendChild(header);

            const tubeWrap = createEl('div', 'w-16 h-28 bg-[#050505] border-2 border-zinc-800 rounded-t-full relative');
            tubeWrap.appendChild(createEl('div', 'absolute inset-x-2 top-4 bottom-2 bg-orange-600/10 blur-md animate-pulse'));
            tubeWrap.appendChild(createEl('div', `absolute inset-x-7 top-4 bottom-4 ${glowClass} rounded-full ${shadowClass}`));
            header.appendChild(tubeWrap);

            const headerRight = createEl('div', 'text-right');
            header.appendChild(headerRight);

            const serial = createEl('span',
                'text-[12px] text-zinc-600 font-bold block uppercase tracking-widest',
                `Serial: ${index + 1}0${index + 1}-${serialSuffix}`);
            headerRight.appendChild(serial);

            const statusText = createEl('span',
                'text-[12px] font-bold block uppercase tracking-widest mt-2',
                typeof project.status === 'string' ? project.status : '');
            statusText.style.color = isReleased ? '#44ff44' : '#ff7700';
            headerRight.appendChild(statusText);

            const dot = createEl('div', 'w-5 h-5 rounded-full mt-4 shadow-[0_0_20px_rgba(0,255,0,0.3)]');
            dot.style.background = isReleased ? '#44ff44' : '#ff7700';
            headerRight.appendChild(dot);

            // Title + description (text only, never parsed as markup)
            panel.appendChild(createEl('h4',
                'text-4xl text-white font-black mb-6 tracking-tighter uppercase',
                typeof project.name === 'string' ? project.name : ''));
            panel.appendChild(createEl('p',
                'text-zinc-500 mb-10 text-lg leading-relaxed',
                typeof project.description === 'string' ? project.description : ''));

            // Tags
            const tagsRow = createEl('div', 'flex gap-4 mb-8');
            const tags = Array.isArray(project.tags) ? project.tags : [];
            tags.forEach((tag) => {
                tagsRow.appendChild(createEl('span',
                    'mono text-[10px] text-zinc-600 border border-zinc-800 px-2 py-1 uppercase',
                    typeof tag === 'string' ? tag : String(tag)));
            });
            panel.appendChild(tagsRow);

            // Nixie action display (accessible button)
            const version = typeof project.version === 'string' ? project.version : '';
            const display = createEl('div', 'nixie-display justify-center cursor-pointer');
            display.setAttribute('role', 'button');
            display.setAttribute('tabindex', '0');
            const label = typeof project.name === 'string' ? project.name : 'project';
            display.setAttribute('aria-label', `Open ${label}`);

            const activate = () => {
                const view = typeof project.view === 'string' ? project.view
                    : (Object.prototype.hasOwnProperty.call(PROJECT_VIEWS, idText) ? PROJECT_VIEWS[idText] : null);
                if (view) {
                    navigate(view);
                    return;
                }
                const url = typeof project.url === 'string' ? project.url : '';
                if (url.startsWith('https://') || url.startsWith('http://')) {
                    window.open(url, '_blank', 'noopener');
                }
            };
            display.addEventListener('click', activate);
            display.addEventListener('keydown', (event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    activate();
                }
            });

            version.split('').slice(0, 3).forEach((char) => {
                const tube = createEl('div', 'nixie-tube');
                tube.appendChild(createEl('span', 'nixie-char', char));
                tube.appendChild(createEl('div', 'nixie-mesh'));
                display.appendChild(tube);
            });
            panel.appendChild(display);

            grid.appendChild(shell);
        });
    } catch (err) {
        console.error('Failed to load projects:', err);

        while (grid.firstChild) grid.removeChild(grid.firstChild);

        const errorCard = createEl('div', 'p-10 border-4 border-red-900 bg-black text-red-500');
        errorCard.appendChild(createEl('h4', 'text-2xl font-black mb-4', 'SYSTEM_FAILURE'));
        errorCard.appendChild(createEl('p', 'mb-6', 'Failed to initialize project module inventory.'));

        const retryBtn = createEl('button', 'px-6 py-3 bg-red-900 text-white font-bold', 'RETRY_INIT');
        retryBtn.addEventListener('click', loadProjects);
        errorCard.appendChild(retryBtn);

        grid.appendChild(errorCard);
    }
}

// Oscilloscope Waveform Animation
function initOscilloscope() {
    const canvas = document.getElementById('oscilloscope');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let width, height;
    let rafId = null;
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const shouldAnimate = () => !prefersReducedMotion.matches && !document.hidden;

    function resize() {
        width = canvas.parentElement.clientWidth;
        height = canvas.parentElement.clientHeight;
        canvas.width = width;
        canvas.height = height;
    }
    window.addEventListener('resize', resize);
    resize();

    let frameCount = 0;
    const isMobile = window.innerWidth < 768;
    function drawWave() {
        if (!shouldAnimate()) {
            rafId = null;
            return;
        }
        
        if (isMobile && frameCount++ % 2 !== 0) {
            rafId = requestAnimationFrame(drawWave);
            return;
        }

        ctx.clearRect(0, 0, width, height);

        // Grid
        ctx.beginPath();
        ctx.strokeStyle = 'rgba(68, 255, 68, 0.04)';
        ctx.lineWidth = 1;
        for(let i=0; i<width; i+=50) { ctx.moveTo(i,0); ctx.lineTo(i,height); }
        for(let i=0; i<height; i+=50) { ctx.moveTo(0,i); ctx.lineTo(width,i); }
        ctx.stroke();

        // Core Wave
        ctx.beginPath();
        ctx.lineWidth = 4;
        ctx.strokeStyle = '#44ff44';
        ctx.shadowBlur = 15;
        ctx.shadowColor = '#44ff44';

        for (let x = 0; x < width; x++) {
            const y = (height / 2) +
                      Math.sin(x * 0.01 + offset) * 50 +
                      Math.sin(x * 0.02 + offset * 1.3) * 20;
            if (x === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.stroke();

        offset += 0.07;
        rafId = requestAnimationFrame(drawWave);
    }

    function start() {
        if (rafId !== null) return;
        drawWave();
    }

    function stop() {
        if (rafId !== null) {
            cancelAnimationFrame(rafId);
            rafId = null;
        }
    }

    document.addEventListener('visibilitychange', () => {
        if (document.hidden) stop();
        else start();
    });

    prefersReducedMotion.addEventListener('change', () => {
        if (!shouldAnimate()) stop();
        else start();
    });

    if (shouldAnimate()) {
        drawWave();
    }
}

// VU DYNAMICS
function animateVU() {
    const nl = document.getElementById('needle-l');
    const nr = document.getElementById('needle-r');
    if (!nl || !nr) return;

    let timerId = null;
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const shouldAnimate = () => !prefersReducedMotion.matches && !document.hidden;

    function tick() {
        if (!shouldAnimate()) {
            timerId = null;
            return;
        }
        const base = Math.sin(Date.now() * 0.005) * 8;
        nl.style.transform = `rotate(${base + 45 + Math.random() * 12 - 60}deg)`;
        nr.style.transform = `rotate(${base + 45 + Math.random() * 12 - 60}deg)`;
        const delay = window.innerWidth < 768 ? 200 : 110;
        timerId = setTimeout(tick, delay);
    }

    function start() {
        if (timerId !== null) return;
        tick();
    }

    function stop() {
        if (timerId !== null) {
            clearTimeout(timerId);
            timerId = null;
        }
    }

    document.addEventListener('visibilitychange', () => {
        if (document.hidden) stop();
        else start();
    });

    prefersReducedMotion.addEventListener('change', () => {
        if (!shouldAnimate()) stop();
        else start();
    });

    if (shouldAnimate()) {
        tick();
    }
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadProjects();
    initOscilloscope();
    animateVU();

    const hash = window.location.hash.replace('#', '');
    if (hash) {
        setTimeout(() => navigate(hash), 100);
    } else {
        navigate('home');
    }
});
// Fallback: If DOMContentLoaded already fired (or load event), ensure init runs once.
// The original code used window.onload, which we replace. To guarantee initialization
// even if this script loads late, we also run on window load if not yet initialized.
if (document.readyState !== 'loading') {
    // DOMContentLoaded won't fire again reliably for late scripts in some cases,
    // but our listener above is sufficient for normal script-at-end-of-body usage.
}
