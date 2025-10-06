"""
Custom Streamlit component for real-time audio visualization
"""
import streamlit.components.v1 as components
import json

def audio_visualizer():
    """Create a real-time audio visualizer component"""
    
    html_code = """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            .audio-container {
                margin: 10px 0;
                padding: 15px;
                border: 1px solid #ddd;
                border-radius: 8px;
                background: #f9f9f9;
            }
            .sound-bar {
                width: 100%;
                height: 30px;
                background: #e0e0e0;
                border-radius: 15px;
                position: relative;
                overflow: hidden;
                margin: 10px 0;
            }
            .sound-fill {
                height: 100%;
                background: linear-gradient(90deg, #4CAF50 0%, #FFC107 50%, #F44336 100%);
                border-radius: 15px;
                transition: width 0.1s ease;
                width: 0%;
            }
            .sound-text {
                text-align: center;
                font-weight: bold;
                margin: 5px 0;
                color: #333;
            }
            .status-indicator {
                display: inline-block;
                width: 10px;
                height: 10px;
                border-radius: 50%;
                margin-right: 5px;
            }
            .status-listening { background: #4CAF50; animation: pulse 1s infinite; }
            .status-silent { background: #666; }
            .status-active { background: #FFC107; }
            .status-loud { background: #F44336; }
            
            @keyframes pulse {
                0% { opacity: 1; }
                50% { opacity: 0.5; }
                100% { opacity: 1; }
            }
        </style>
    </head>
    <body>
        <div class="audio-container">
            <div style="display: flex; align-items: center; justify-content: center; margin-bottom: 10px;">
                <span class="status-indicator status-silent" id="status-dot"></span>
                <span id="status-text">Click microphone to start</span>
            </div>
            <div class="sound-bar">
                <div class="sound-fill" id="sound-fill"></div>
            </div>
            <div class="sound-text" id="sound-level">🔇 Silent</div>
        </div>

        <script>
        let audioContext;
        let analyser;
        let microphone;
        let dataArray;
        let animationId;
        let isListening = false;

        async function startAudioAnalysis() {
            try {
                audioContext = new (window.AudioContext || window.webkitAudioContext)();
                analyser = audioContext.createAnalyser();
                analyser.fftSize = 256;
                
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                microphone = audioContext.createMediaStreamSource(stream);
                microphone.connect(analyser);
                
                dataArray = new Uint8Array(analyser.frequencyBinCount);
                isListening = true;
                
                updateStatus('Listening...', 'listening');
                animate();
                
            } catch (error) {
                console.error('Error accessing microphone:', error);
                updateStatus('Microphone access denied', 'silent');
            }
        }

        function stopAudioAnalysis() {
            if (microphone) {
                microphone.disconnect();
                microphone = null;
            }
            if (audioContext) {
                audioContext.close();
                audioContext = null;
            }
            if (animationId) {
                cancelAnimationFrame(animationId);
                animationId = null;
            }
            isListening = false;
            updateStatus('Stopped', 'silent');
            updateSoundLevel(0);
        }

        function animate() {
            if (!isListening) return;
            
            analyser.getByteFrequencyData(dataArray);
            
            // Calculate average volume
            let sum = 0;
            for (let i = 0; i < dataArray.length; i++) {
                sum += dataArray[i];
            }
            const average = sum / dataArray.length;
            const percentage = (average / 255) * 100;
            
            updateSoundLevel(percentage);
            animationId = requestAnimationFrame(animate);
        }

        function updateSoundLevel(level) {
            const fill = document.getElementById('sound-fill');
            const text = document.getElementById('sound-level');
            const statusDot = document.getElementById('status-dot');
            
            fill.style.width = level + '%';
            
            if (level > 70) {
                text.textContent = '🔊 Loud (' + Math.round(level) + '%)';
                statusDot.className = 'status-indicator status-loud';
            } else if (level > 40) {
                text.textContent = '🔉 Medium (' + Math.round(level) + '%)';
                statusDot.className = 'status-indicator status-active';
            } else if (level > 10) {
                text.textContent = '🔈 Quiet (' + Math.round(level) + '%)';
                statusDot.className = 'status-indicator status-listening';
            } else {
                text.textContent = '🔇 Silent (' + Math.round(level) + '%)';
                statusDot.className = 'status-indicator status-silent';
            }
        }

        function updateStatus(text, status) {
            document.getElementById('status-text').textContent = text;
            const statusDot = document.getElementById('status-dot');
            statusDot.className = 'status-indicator status-' + status;
        }

        // Monitor recording button state
        const observer = new MutationObserver(() => {
            const recordButton = document.querySelector('[data-testid="audio-recorder"] button');
            if (recordButton) {
                const isRecording = recordButton.style.backgroundColor.includes('rgb(255, 75, 75)');
                if (isRecording && !isListening) {
                    startAudioAnalysis();
                } else if (!isRecording && isListening) {
                    stopAudioAnalysis();
                }
            }
        });

        observer.observe(document.body, { childList: true, subtree: true });

        // Initialize
        updateStatus('Ready to record', 'silent');
        </script>
    </body>
    </html>
    """
    
    return components.html(html_code, height=120)

# Export for use in main app
__all__ = ['audio_visualizer']
