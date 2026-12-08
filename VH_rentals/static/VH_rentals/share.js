/* VH Rentals — Unified Property Sharing Module (Favorite Photo + Details + Link) */
(function (window) {
    'use strict';

    let currentShare = null;

    function buildMessage(data) {
        const rentFormatted = Number(data.price || 0).toLocaleString('en-IN');
        return `🏠 VH RENTALS\n\n${data.title || ''}\n\nRent: ₹${rentFormatted} / Month\nArea: ${data.area || ''}\n\nView Property:\n${data.url || ''}`;
    }

    function copyToClipboard(text) {
        if (navigator.clipboard && window.isSecureContext) {
            return navigator.clipboard.writeText(text).catch(() => fallbackCopy(text));
        }
        return Promise.resolve(fallbackCopy(text));
    }

    function fallbackCopy(text) {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); } catch (e) {}
        document.body.removeChild(ta);
    }

    function notify(msg) {
        if (typeof window.showToast === 'function') {
            window.showToast(msg);
        } else if (typeof window.showDetailToast === 'function') {
            window.showDetailToast(msg, false);
        } else {
            const toast = document.getElementById('vh-share-toast');
            if (toast) {
                toast.textContent = msg;
                toast.classList.remove('opacity-0', 'translate-y-4');
                setTimeout(() => toast.classList.add('opacity-0', 'translate-y-4'), 2400);
            }
        }
    }

    function ensureModal() {
        if (document.getElementById('vh-unified-share-modal')) return;
        const modal = document.createElement('div');
        modal.id = 'vh-unified-share-modal';
        modal.className = 'fixed inset-0 z-[220] bg-slate-900/65 backdrop-blur-sm hidden items-center justify-center p-4';
        modal.innerHTML = `
            <div class="bg-white dark:bg-slate-900 w-full max-w-md rounded-3xl p-5 sm:p-6 border border-slate-200 dark:border-slate-800 shadow-2xl space-y-3.5 text-slate-800 dark:text-slate-100">
                <div class="flex items-center justify-between">
                    <h3 class="text-base font-extrabold">Share Property</h3>
                    <button type="button" id="vh-share-close" class="w-8 h-8 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-500 flex items-center justify-center hover:bg-slate-200"><i class="fa-solid fa-times"></i></button>
                </div>
                <div id="vh-share-photo-wrap" class="hidden rounded-2xl overflow-hidden border border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-slate-800 aspect-[16/10] relative">
                    <img id="vh-share-photo-img" src="" alt="Favorite Photo" class="w-full h-full object-contain">
                    <a id="vh-share-download-btn" href="#" download class="absolute bottom-2 right-2 px-3 py-1.5 rounded-xl bg-slate-900/85 hover:bg-slate-900 text-white text-[11px] font-bold flex items-center gap-1.5 shadow">
                        <i class="fa-solid fa-download"></i><span>Download Photo</span>
                    </a>
                </div>
                <textarea id="vh-share-text" readonly rows="6" class="w-full p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-medium outline-none resize-none"></textarea>
                <div class="grid grid-cols-2 gap-2">
                    <button type="button" id="vh-share-copy-details" class="py-2.5 px-3 rounded-xl bg-slate-900 dark:bg-slate-700 hover:bg-slate-800 text-white text-xs font-bold flex items-center justify-center gap-1.5">
                        <i class="fa-regular fa-copy"></i><span>Copy Details</span>
                    </button>
                    <button type="button" id="vh-share-copy-link" class="py-2.5 px-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold flex items-center justify-center gap-1.5">
                        <i class="fa-solid fa-link"></i><span>Copy Link</span>
                    </button>
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <button type="button" id="vh-share-native-photo" class="hidden py-2.5 px-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center justify-center gap-1.5">
                        <i class="fa-solid fa-image"></i><span>Share Photo</span>
                    </button>
                    <a id="vh-share-wa-btn" href="#" target="_blank" rel="noopener noreferrer" class="sm:col-span-2 py-3 px-4 rounded-xl bg-[#25D366] hover:bg-[#1ebe5d] text-white text-xs font-bold flex items-center justify-center gap-2">
                        <i class="fa-brands fa-whatsapp text-sm"></i><span>Share via WhatsApp</span>
                    </a>
                </div>
                <div id="vh-share-toast" class="text-center text-[11px] font-bold text-emerald-600 opacity-0 translate-y-4 transition-all duration-200 pointer-events-none"></div>
            </div>
        `;
        document.body.appendChild(modal);

        modal.addEventListener('click', e => { if (e.target === modal) closeModal(); });
        document.getElementById('vh-share-close').addEventListener('click', closeModal);
        document.getElementById('vh-share-copy-details').addEventListener('click', () => {
            if (!currentShare) return;
            copyToClipboard(currentShare.message).then(() => notify('Property details copied!'));
        });
        document.getElementById('vh-share-copy-link').addEventListener('click', () => {
            if (!currentShare) return;
            copyToClipboard(currentShare.url).then(() => notify('Property link copied!'));
        });
        document.getElementById('vh-share-native-photo').addEventListener('click', () => {
            if (currentShare) invokeNativeShare(currentShare);
        });
    }

    function openModal(data) {
        ensureModal();
        currentShare = data;
        const wrap = document.getElementById('vh-share-photo-wrap');
        const img = document.getElementById('vh-share-photo-img');
        const dl = document.getElementById('vh-share-download-btn');
        const nativeBtn = document.getElementById('vh-share-native-photo');
        const waBtn = document.getElementById('vh-share-wa-btn');

        if (data.sharePhoto) {
            img.src = data.sharePhoto;
            dl.href = data.sharePhoto;
            dl.setAttribute('download', `vh-property-${data.id || 'photo'}.jpg`);
            wrap.classList.remove('hidden');
        } else {
            wrap.classList.add('hidden');
        }

        document.getElementById('vh-share-text').value = data.message;
        waBtn.href = 'https://wa.me/?text=' + encodeURIComponent(data.message);

        if (navigator.share) {
            nativeBtn.classList.remove('hidden');
            waBtn.classList.remove('sm:col-span-2');
        } else {
            nativeBtn.classList.add('hidden');
            waBtn.classList.add('sm:col-span-2');
        }

        const modal = document.getElementById('vh-unified-share-modal');
        modal.classList.remove('hidden');
        modal.classList.add('flex');
    }

    function closeModal() {
        const modal = document.getElementById('vh-unified-share-modal');
        if (modal) {
            modal.classList.add('hidden');
            modal.classList.remove('flex');
        }
    }

    async function invokeNativeShare(data) {
        if (!navigator.share) {
            openModal(data);
            return;
        }
        try {
            if (data.sharePhoto && navigator.canShare) {
                const resp = await fetch(data.sharePhoto, { credentials: 'same-origin' });
                if (resp.ok) {
                    const blob = await resp.blob();
                    const mime = blob.type && blob.type.startsWith('image/') ? blob.type : 'image/jpeg';
                    const ext = mime.split('/')[1] || 'jpg';
                    const imageFile = new File([blob], `vh-property-${data.id || 'photo'}.${ext}`, { type: mime });
                    if (navigator.canShare({ files: [imageFile] })) {
                        await navigator.share({
                            files: [imageFile],
                            title: data.title || 'VH Rentals',
                            text: data.message,
                            url: data.url
                        });
                        return;
                    }
                }
            }
            await navigator.share({
                title: data.title || 'VH Rentals',
                text: data.message,
                url: data.url
            });
        } catch (err) {
            if (err && err.name === 'AbortError') return;
            openModal(data);
        }
    }

    function isMobileDevice() {
        return /Android|iPhone|iPad|iPod/i.test(navigator.userAgent || '') || (navigator.maxTouchPoints > 1 && window.innerWidth < 900);
    }

    window.VHShare = {
        open: function (raw) {
            const absUrl = raw.url && raw.url.startsWith('http')
                ? raw.url
                : window.location.origin + (raw.url || `/property/${raw.id}/`);
            const data = {
                id: raw.id,
                title: raw.title || '',
                price: raw.price || 0,
                area: raw.area || '',
                url: absUrl,
                sharePhoto: raw.sharePhoto || ''
            };
            data.message = buildMessage(data);

            if (isMobileDevice() && navigator.share) {
                invokeNativeShare(data);
            } else {
                openModal(data);
            }
        },
        close: closeModal
    };
})(window);
