// Function to play text with Atatürk's voice
async function playTextWithAtaturkVoice(text, language = 'tr') {
    try {
        const response = await fetch('/api/tts', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                text: text,
                language: language
            })
        });

        if (!response.ok) {
            throw new Error('TTS request failed');
        }

        const audioBlob = await response.blob();
        
        const audio = new Audio(URL.createObjectURL(audioBlob));
        
        await audio.play();
        
        audio.onended = () => {
            URL.revokeObjectURL(audio.src);
        };
        
    } catch (error) {
        console.error('Error playing TTS:', error);
    }
}

// Add click event listeners to play buttons
document.addEventListener('DOMContentLoaded', () => {
    const playButtons = document.querySelectorAll('.action-btn[data-action="play"]');
    playButtons.forEach(button => {
        button.addEventListener('click', () => {
            const messageText = button.closest('.chat-message').querySelector('.message-text').textContent;
            const language = document.querySelector('.lang-btn.active').dataset.lang || 'tr';
            playTextWithAtaturkVoice(messageText, language);
        });
    });
}); 