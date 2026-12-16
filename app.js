// Router / Navigation Logic
function navigate(pageId) {
    const views = document.querySelectorAll('.page-view');
    const btns = document.querySelectorAll('.nav-btn');
    
    views.forEach(v => v.classList.remove('active'));
    btns.forEach(b => b.classList.remove('active'));

    const targetView = document.getElementById(`view-${pageId}`);
    if (targetView) {
        targetView.classList.add('active');
    }

    const activeBtn = document.querySelector(`.nav-btn[data-id="${pageId}"]`);
    if (activeBtn) activeBtn.classList.add('active');

    window.scrollTo({ top: 0, behavior: 'smooth' });
    window.location.hash = pageId;
}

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
    try {
        const response = await fetch('projects.json');
        const data = await response.json();
        const grid = document.getElementById('project-grid');

        if (!grid) return;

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

            // Card shell
            const shell = createEl('div', 'wood-texture p-1 border-4 border-zinc-950 rounded-lg');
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
    }
}

// Oscilloscope Waveform Animation
function initOscilloscope() {
    const canvas = document.getElementById('oscilloscope');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let width, height;

    function resize() {
        width = canvas.parentElement.clientWidth;
        height = canvas.parentElement.clientHeight;
        canvas.width = width;
        canvas.height = height;
    }
    window.addEventListener('resize', resize);
    resize();

    let offset = 0;
    function drawWave() {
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
        requestAnimationFrame(drawWave);
    }
    drawWave();
}

// VU DYNAMICS
function animateVU() {
    const nl = document.getElementById('needle-l');
    const nr = document.getElementById('needle-r');
    if (!nl || !nr) return;
    
    const base = Math.sin(Date.now() * 0.005) * 8;
    nl.style.transform = `rotate(${base + 45 + Math.random() * 12 - 60}deg)`;
    nr.style.transform = `rotate(${base + 45 + Math.random() * 12 - 60}deg)`;
    setTimeout(animateVU, 110);
}

// Initialize
window.onload = () => {
    loadProjects();
    initOscilloscope();
    animateVU();
    
    const hash = window.location.hash.replace('#', '');
    if (hash) {
        setTimeout(() => navigate(hash), 100);
    }
};
