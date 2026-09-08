/* Rest Timer and Workout Logger Helper for BarCraft */

class RestTimer {
    constructor() {
        this.remaining = 0;
        this.interval = null;
        this.bar = document.getElementById('globalTimerBar');
        this.display = document.getElementById('globalTimerDisplay');
        this.audioCtx = null;

        this.initControls();
    }

    initControls() {
        const btnAdd15 = document.getElementById('globalTimerAdd15');
        const btnAdd30 = document.getElementById('globalTimerAdd30');
        const btnSkip = document.getElementById('globalTimerSkip');

        if (btnAdd15) btnAdd15.addEventListener('click', () => this.addSeconds(15));
        if (btnAdd30) btnAdd30.addEventListener('click', () => this.addSeconds(30));
        if (btnSkip) btnSkip.addEventListener('click', () => this.stop());
    }

    start(seconds) {
        if (!seconds || seconds <= 0) return;
        this.remaining = parseInt(seconds, 10);
        this.updateDisplay();

        if (this.bar) {
            this.bar.classList.remove('d-none');
        }

        if (this.interval) clearInterval(this.interval);

        this.interval = setInterval(() => {
            this.remaining--;
            this.updateDisplay();

            if (this.remaining <= 0) {
                this.finish();
            }
        }, 1000);
    }

    addSeconds(secs) {
        this.remaining += secs;
        this.updateDisplay();
    }

    updateDisplay() {
        if (!this.display) return;
        const mins = Math.floor(Math.max(0, this.remaining) / 60);
        const secs = Math.max(0, this.remaining) % 60;
        this.display.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
    }

    stop() {
        if (this.interval) clearInterval(this.interval);
        this.interval = null;
        this.remaining = 0;
        if (this.bar) {
            this.bar.classList.add('d-none');
        }
    }

    finish() {
        this.stop();
        this.playBeep();
        if ("vibrate" in navigator) {
            try {
                navigator.vibrate([200, 100, 200, 100, 300]);
            } catch (e) {
                // Ignore mobile restrictions
            }
        }
    }

    playBeep() {
        try {
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            if (!AudioContext) return;
            const ctx = new AudioContext();
            
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.connect(gain);
            gain.connect(ctx.destination);

            osc.type = 'sine';
            osc.frequency.setValueAtTime(587.33, ctx.currentTime); // D5
            osc.frequency.setValueAtTime(880, ctx.currentTime + 0.15); // A5
            gain.gain.setValueAtTime(0.3, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.5);

            osc.start(ctx.currentTime);
            osc.stop(ctx.currentTime + 0.5);
        } catch (e) {
            console.log("Audio alert not allowed or not supported", e);
        }
    }
}

// Instantiate global rest timer
window.workoutTimer = new RestTimer();

// Quick Stepper Handler (+ and - buttons)
document.addEventListener('click', function(e) {
    if (e.target.closest('.btn-step-minus')) {
        const btn = e.target.closest('.btn-step-minus');
        const targetId = btn.getAttribute('data-target');
        const input = document.getElementById(targetId);
        if (input) {
            const step = parseInt(input.getAttribute('step') || '1', 10);
            const min = parseInt(input.getAttribute('min') || '0', 10);
            let val = parseInt(input.value || '0', 10);
            if (val - step >= min) {
                input.value = val - step;
            }
        }
    } else if (e.target.closest('.btn-step-plus')) {
        const btn = e.target.closest('.btn-step-plus');
        const targetId = btn.getAttribute('data-target');
        const input = document.getElementById(targetId);
        if (input) {
            const step = parseInt(input.getAttribute('step') || '1', 10);
            let val = parseInt(input.value || '0', 10);
            input.value = val + step;
        }
    }
});
