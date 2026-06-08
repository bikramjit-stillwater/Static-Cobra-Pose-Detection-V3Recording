/**
 * Pose recorder - uses MediaRecorder API to capture video from camera.
 * Dispatches events: recording-stopping, recording-ready, recording-cleared
 */
(function () {
    'use strict';

    let stream = null;
    let recorder = null;
    let chunks = [];
    let mimeType = '';
    let timerHandle = null;
    let startTime = 0;

    const preview = document.getElementById('record-preview');
    const timerEl = document.getElementById('record-timer');
    const btnStartCam = document.getElementById('btn-start-camera');
    const btnStartRec = document.getElementById('btn-start-record');
    const btnStopRec = document.getElementById('btn-stop-record');
    const btnDiscard = document.getElementById('btn-discard');

    function pickMimeType() {
        const candidates = [
            'video/mp4;codecs=h264',
            'video/mp4',
            'video/webm;codecs=vp9,opus',
            'video/webm;codecs=vp8,opus',
            'video/webm',
        ];
        for (const t of candidates) {
            if (window.MediaRecorder && MediaRecorder.isTypeSupported(t)) {
                return t;
            }
        }
        return '';
    }

    async function startCamera() {
        if (stream) return;
        try {
            stream = await navigator.mediaDevices.getUserMedia({
                video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } },
                audio: false,
            });
            preview.srcObject = stream;
            preview.play();
            btnStartCam.disabled = true;
            btnStartRec.disabled = false;
        } catch (err) {
            console.error('Camera error:', err);
            alert('Could not access camera: ' + err.message);
        }
    }

    function startRecording() {
        if (!stream) return;
        chunks = [];
        mimeType = pickMimeType();
        const options = mimeType ? { mimeType } : {};
        try {
            recorder = new MediaRecorder(stream, options);
        } catch (e) {
            console.error('Recorder error:', e);
            alert('Recording not supported on this browser: ' + e.message);
            return;
        }
        recorder.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunks.push(e.data); };
        recorder.onstop = () => {
            const finalMime = mimeType || 'video/webm';
            const blob = new Blob(chunks, { type: finalMime });
            const event = new CustomEvent('recording-ready', { detail: { blob, mimeType: finalMime } });
            document.dispatchEvent(event);
            btnDiscard.style.display = '';
        };
        recorder.start();
        startTime = Date.now();
        timerEl.classList.add('active');
        timerHandle = setInterval(updateTimer, 200);
        btnStartRec.disabled = true;
        btnStopRec.disabled = false;
        btnStartCam.disabled = true;
    }

    function stopRecording() {
        if (!recorder || recorder.state !== 'recording') return;
        document.dispatchEvent(new CustomEvent('recording-stopping'));
        recorder.stop();
        clearInterval(timerHandle);
        timerEl.classList.remove('active');
        btnStopRec.disabled = true;
        btnStartRec.disabled = false;
    }

    function updateTimer() {
        const elapsed = Math.floor((Date.now() - startTime) / 1000);
        const m = String(Math.floor(elapsed / 60)).padStart(2, '0');
        const s = String(elapsed % 60).padStart(2, '0');
        timerEl.textContent = `${m}:${s}`;
    }

    function reset() {
        if (recorder && recorder.state === 'recording') {
            try { recorder.stop(); } catch (_) {}
        }
        if (stream) {
            stream.getTracks().forEach(t => t.stop());
            stream = null;
        }
        preview.srcObject = null;
        chunks = [];
        recorder = null;
        clearInterval(timerHandle);
        timerEl.classList.remove('active');
        timerEl.textContent = '00:00';
        btnStartCam.disabled = false;
        btnStartRec.disabled = true;
        btnStopRec.disabled = true;
        btnDiscard.style.display = 'none';
        document.dispatchEvent(new CustomEvent('recording-cleared'));
    }

    window.PoseRecorder = { startCamera, startRecording, stopRecording, reset };
})();
