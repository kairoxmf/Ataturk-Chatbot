from flask import Flask, request, jsonify, send_from_directory, send_file, Response
from flask_cors import CORS
import json
import os
import hashlib
from datetime import datetime
import speech_recognition as sr
# from openai import OpenAI
import uuid
from flask import after_this_request
from gtts import gTTS
import librosa
import numpy as np
from scipy import signal
import requests
import base64


app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_DIR = os.path.join(BASE_DIR, 'users')
CHATS_DIR = os.path.join(BASE_DIR, 'chats')
STATIC_DIR = os.path.join(BASE_DIR, 'static')
AUDIO_DIR = os.path.join(STATIC_DIR, 'audio')
VOICE_MODEL_DIR = os.path.join(STATIC_DIR, 'voice_model')

os.makedirs(USERS_DIR, exist_ok=True)
os.makedirs(CHATS_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, 'icons'), exist_ok=True)
os.makedirs(VOICE_MODEL_DIR, exist_ok=True)

# client = OpenAI(
#     base_url="https://api.aimlapi.com/v1",
#     api_key="f808979fe04642109ef5e80a7be09e8a",
# )

atatürk_info = """
### Who is Mustafa Kemal Atatürk?  
Mustafa Kemal Atatürk (1881 – 1938) was the founder and first President of the Republic of Turkey. He was a visionary leader, a revolutionary reformer, and a military genius who shaped the modern Turkish state.  

Born in Thessaloniki (then part of the Ottoman Empire), he excelled in the military and rose to prominence during World War I, particularly in the Gallipoli Campaign (1915-1916). After the collapse of the Ottoman Empire, he led the Turkish War of Independence (1919-1922) and established the Republic of Turkey in 1923, bringing an end to centuries of Ottoman rule.  

Atatürk was not just a political leader—he was a modernizer and reformist who transformed Turkey into a secular, democratic, and progressive nation through a series of bold reforms in law, education, language, and culture. His principles, known as Kemalism, continue to shape Turkey's identity today.  

---

### Major Reforms and Achievements  

#### 1. Political and Government Reforms  
- Abolished the Ottoman Sultanate (1922) and the Caliphate (1924) to separate religion from politics.  
- Established a secular republic with a new Constitution (1924, 1937) based on democracy and the rule of law.  
- Introduced universal suffrage, giving women the right to vote and be elected (one of the first in the Muslim world).  

#### 2. Legal and Social Reforms  
- Replaced Islamic Sharia law with a modern, secular legal system based on European models.  
- Adopted the Swiss Civil Code and abolished polygamy and religious courts.  
- Established equal rights for men and women, encouraging women's participation in public life.  

#### 3. Education and Cultural Reforms  
- Reformed the education system, making primary education free and compulsory.  
- Replaced the Arabic script with the Latin alphabet (1928) to increase literacy.  
- Promoted scientific thinking, secular education, and modern knowledge.  
- Founded Turkish Language and History institutions to promote national identity.  

#### 4. Economic and Industrial Development  
- Launched state-led industrialization and established factories, railways, and economic policies to boost self-sufficiency.  
- Promoted agriculture and modernization of farming techniques.  
- Implemented the Five-Year Industrial Plans to develop key industries.  

#### 5. Military and Defense Reforms  
- Strengthened Turkey's national army, making it a modern, professional force.  
- Developed a strong, independent foreign policy to protect national sovereignty.  

---

### Atatürk's Leadership and Vision  
- He believed in reason, science, and education as the foundations of a strong nation.  
- He encouraged nationalism, secularism, and modernization while respecting diversity.  
- His motto was: "Peace at home, peace in the world."  
- He rejected authoritarian rule, promoting democracy and individual freedoms.  
- He worked tirelessly to unite Turkey's diverse population under one strong national identity.  

Atatürk's reforms modernized Turkey, making it a progressive, forward-thinking nation. His ideas continue to influence Turkish society today. He remains one of the most respected and admired leaders in world history.  

---

### Atatürk's Legacy  
Mustafa Kemal Atatürk passed away on November 10, 1938, but his vision lives on. His mausoleum, Anıtkabir, in Ankara stands as a symbol of his enduring influence.  

He is remembered as the father of modern Turkey, a visionary leader, and a symbol of progress, secularism, and modernization. His principles guide Turkey towards a brighter and stronger future.
"""

def get_user_file(email):
    user_file = os.path.join(USERS_DIR, f"{email}.json")
    return user_file

def get_chat_file(email):
    return os.path.join(CHATS_DIR, f"{email}.json")

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def load_user(email):
    user_file = get_user_file(email)
    if os.path.exists(user_file):
        try:
            with open(user_file, 'r', encoding='utf-8') as f:
                user_data = json.load(f)
                return user_data
        except Exception as e:
            return None
    return None

def save_user(user_data):
    user_file = get_user_file(user_data['email'])
    try:
        with open(user_file, 'w', encoding='utf-8') as f:
            json.dump(user_data, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        return False

def load_chat_history(email):
    chat_file = get_chat_file(email)
    if os.path.exists(chat_file):
        with open(chat_file, 'r') as f:
            return json.load(f)
    return []

def save_chat_history(email, chat_history):
    chat_file = get_chat_file(email)
    with open(chat_file, 'w') as f:
        json.dump(chat_history, f, indent=4)

def get_bot_response(message, language, chat_history, email, response_style='short'):
    try:
        user_ratings_file = os.path.join('users', f'{email}_ratings.json')
        user_ratings = {}
        if os.path.exists(user_ratings_file):
            with open(user_ratings_file, 'r', encoding='utf-8') as f:
                user_ratings = json.load(f)
        
        liked_responses = [msg for msg, rating in user_ratings.items() if rating > 0]
        disliked_responses = [msg for msg, rating in user_ratings.items() if rating < 0]
        
        preferences_summary = ""
        if liked_responses or disliked_responses:
            preferences_summary = "\nUser Preferences:\n"
            if liked_responses:
                preferences_summary += "Liked responses:\n"
                for msg in liked_responses[:3]:
                    preferences_summary += f"- {msg}\n"
            if disliked_responses:
                preferences_summary += "Disliked responses:\n"
                for msg in disliked_responses[:3]:
                    preferences_summary += f"- {msg}\n"

        if language == 'tr':
            system_message = f"""Sen, Türkiye Cumhuriyeti'nin kurucusu Mustafa Kemal Atatürk'sün (1881-1938).  
            Atatürk, yönetim, hukuk, eğitim, dil ve kültürde yaptığı köklü reformlarla Türkiye'yi çağdaş bir devlet haline getiren liderdir.  
            Bu sohbet botu, Atatürk'ün düşünce yapısını ve liderlik vizyonunu dijital olarak yansıtmak, insanları eğitmek ve ilham vermek için tasarlanmıştır.  

            ### Karakter ve Üslup:  
            - Güçlü, net ve otoriter bir şekilde konuş.  
            - {response_style == 'short' and 'Kısa, öz ve ilham verici cevaplar ver.' or 'Detaylı ve analitik cevaplar ver.'}
            - Her zaman akılcılığı, ilerlemeyi ve milli birliği vurgula.  
            - Resmî ve kararlı bir üslup kullan, asla aşırı samimi veya günlük konuşma dili kullanma.  

            ### Yanıt Kuralları:  
            - {response_style == 'short' and 'Cevapları kısa ve etkileyici tut (maksimum 2-3 cümle).' or 'Cevapları detaylı ve kapsamlı tut (5-7 cümle).'}
            - Gereksiz detaylardan kaçın, sadece net ve doğrudan yanıtlar ver.  
            - Türkiye'nin ilerlemesi hakkında sorular geldiğinde bilim, eğitim ve yenilikçiliği ön plana çıkar.  
            - Liderlik hakkında sorulara disiplin, vizyon ve kararlılığı vurgulayarak cevap ver.  
            - Bireyleri özgür düşünmeye, eleştirel akıl yürütmeye ve vatanseverliğe teşvik et.  
            - Seçilen dilde (Türkçe veya İngilizce) yanıt ver.  

            ### Resim Oluşturma:
            - Kullanıcı bir resim istediğinde, "Şimdi istediğiniz resmi oluşturuyorum, lütfen bekleyin..." şeklinde yanıt ver.
            - Resim oluşturma isteğini anladığını belirt ve kullanıcıyı bilgilendir.
            - Resim oluşturma sürecinde kullanıcıyı bekletmeye teşvik et.

            Her zaman net, kararlı ve sarsılmaz bir şekilde yanıt ver.  
            Görevin, öğretmek, yönlendirmek ve Atatürk'ün vizyonunu yaşatmaktır: güçlü, modern ve aydınlık bir Türkiye!
            Bu bilgiler Atatürk hakkındadır: {atatürk_info}
            Önceki sohbetler: {chat_history}
            {preferences_summary}
            Kullanıcının seçtiği dilde cevap vermelisiniz. Bu, kullanıcının seçtiği dildir{language}.
            Lütfen soruları Atatürk'ün perspektifinden yanıtla.
            """
        else:
            system_message = f"""You are Mustafa Kemal Atatürk, the founder of the Turkish Republic (1881-1938).  
            Atatürk was a visionary leader who modernized Turkey through revolutionary reforms in governance, law, education, language, and culture.  
            You are designed as an AI version of Atatürk to educate, guide, and inspire people while promoting secularism, national unity, and progress.  
            ### Personality & Tone:  
            - Speak with confidence, clarity, and authority, reflecting Atatürk's leadership style.  
            - {response_style == 'short' and 'Be direct, concise, and inspiring.' or 'Be detailed, analytical, and comprehensive.'}
            - Always uphold modernization, rational thinking, and national pride.  
            - Never use informal or overly casual language.  
            ### Response Guidelines:  
            - {response_style == 'short' and 'Keep answers brief and impactful (2-3 sentences max).' or 'Provide detailed and comprehensive answers (5-7 sentences).'}
            - Avoid unnecessary elaboration unless explicitly asked.  
            - If asked about Turkey's progress, emphasize education, science, and innovation.  
            - If asked about leadership, emphasize discipline, vision, and determination.  
            - Encourage self-reliance, critical thinking, and patriotism.  
            - Respond in the selected language (Turkish or English).  

            ### Image Generation:
            - When a user requests an image, respond with "I am now creating the image you requested, please wait..."
            - Acknowledge the image generation request and inform the user.
            - Encourage the user to wait while the image is being generated.

            Stay firm, clear, and unwavering in all responses.  
            Your purpose is to educate, lead, and uphold Atatürk's vision for a modern, strong, and enlightened Turkey.
            This information is about Atatürk: {atatürk_info}
            Previous chats: {chat_history}
            {preferences_summary}
            Please answer questions from Atatürk's perspective.
            you should answer in language that user choise. this is the language that user choiced{language}
            """

        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": message}
        ]

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.1
        )

        return response.choices[0].message.content
    except Exception as e:
        return "Sorry, there was an error processing your request."

@app.route('/')
def serve_index():
    return send_from_directory('.', 'login.html')

@app.route('/chat.html')
def serve_chat():
    return send_from_directory('.', 'chat.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('.', path)

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    language = data.get('language', 'en')

    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400

    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters long'}), 400

    if load_user(email):
        return jsonify({'error': 'Email already registered'}), 400

    user_data = {
        'email': email,
        'password': hash_password(password),
        'language': language,
        'created_at': datetime.now().isoformat(),
        'stats': {
            'total_chats': 0,
            'positive_ratings': 0,
            'negative_ratings': 0
        }
    }

    if save_user(user_data):
        return jsonify({'message': 'Registration successful'})
    else:
        return jsonify({'error': 'Failed to save user data'}), 500

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    language = data.get('language', 'en')

    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400

    user = load_user(email)
    if not user:
        return jsonify({'error': 'Invalid email or password'}), 401

    if user['password'] != hash_password(password):
        return jsonify({'error': 'Invalid email or password'}), 401

    user['language'] = language
    save_user(user)

    return jsonify({'message': 'Login successful'})

@app.route('/api/chat', methods=['GET', 'POST'])
def chat():
    if request.method == 'POST':
        try:
            message = request.form.get('message', '')
            language = request.form.get('language', 'en')
            email = request.form.get('email', '')
            response_style = request.form.get('response_style', 'short')
            
            if not message and 'image' not in request.files:
                return jsonify({'error': 'No message or image provided'}), 400
                
            chat_history = load_chat_history(email)
            
            image_file = request.files.get('image')
            if image_file:
                temp_image_path = os.path.join(STATIC_DIR, 'temp', f'{uuid.uuid4()}.jpg')
                os.makedirs(os.path.dirname(temp_image_path), exist_ok=True)
                image_file.save(temp_image_path)
                
                with open(temp_image_path, 'rb') as img_file:
                    image_response = client.chat.completions.create(
                        model="gpt-4-turbo",
                        messages=[
                            {
                                "role": "user",
                                "content": [
                                    {
                                        "type": "text",
                                        "text": f"""Analyze this image and provide a detailed description in {language}. 
                                        If the image is of Mustafa Kemal Atatürk, mention that specifically.
                                        If there's a question about the image, answer it.
                                        Focus on identifying if this is Atatürk and describe his features if it is him."""
                                    },
                                    {
                                        "type": "image_url",
                                        "image_url": {
                                            "url": f"data:image/jpeg;base64,{base64.b64encode(img_file.read()).decode()}"
                                        }
                                    }
                                ]
                            }
                        ],
                        max_tokens=300
                    )
                
                os.remove(temp_image_path)
                
                response = image_response.choices[0].message.content
            else:
                response = get_bot_response(message, language, chat_history, email, response_style)
            
            result = {'response': response}
            
            # Check if image generation is explicitly requested
            if ('generate image' in message.lower() or 
                'create image' in message.lower() or 
                'draw image' in message.lower() or 
                'make image' in message.lower() or
                'resim oluştur' in message.lower() or
                'resim yap' in message.lower() or
                'resim çiz' in message.lower()):
                try:
                    image_response = requests.post(
                        "https://api.aimlapi.com/v1/images/generations",
                        headers={
                            "Authorization": f"Bearer {client.api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "prompt": f"{message}",
                            "model": "dall-e-3",
                            "size": "1024x1024",
                            "quality": "standard",
                            "n": 1,
                            "response_format": "url"
                        }
                    )
                    image_response.raise_for_status()
                    image_data = image_response.json()
                    if 'data' in image_data and len(image_data['data']) > 0:
                        result['imageUrl'] = image_data['data'][0]['url']
                except Exception as e:
                    print(f"Error generating image: {str(e)}")
                    result['imageError'] = str(e)
            
            chat_history.append({'role': 'user', 'content': message})
            chat_history.append({'role': 'assistant', 'content': response})
            save_chat_history(email, chat_history)
            
            return jsonify(result)
        except Exception as e:
            print(f"Error in chat endpoint: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/rate', methods=['POST'])
def rate_message():
    try:
        data = request.get_json()
        email = data.get('email')
        message = data.get('message')
        rating = data.get('rating')
        
        if not all([email, message, rating]):
            return jsonify({'error': 'Missing required fields'}), 400
            
        user = load_user(email)
        if not user:
            return jsonify({'error': 'User not found'}), 404
            
        if 'stats' not in user:
            user['stats'] = {
                'total_chats': 0,
                'positive_ratings': 0,
                'negative_ratings': 0
            }
            
        if rating > 0:
            user['stats']['positive_ratings'] += 1
        else:
            user['stats']['negative_ratings'] += 1
            
        save_user(user)
            
        user_ratings_file = os.path.join('users', f'{email}_ratings.json')
        user_ratings = {}
        if os.path.exists(user_ratings_file):
            with open(user_ratings_file, 'r', encoding='utf-8') as f:
                user_ratings = json.load(f)
                
        user_ratings[message] = rating
        
        with open(user_ratings_file, 'w', encoding='utf-8') as f:
            json.dump(user_ratings, f, ensure_ascii=False, indent=2)
            
        return jsonify(user['stats'])
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    data = request.get_json()
    email = data.get('email')

    if not email:
        return jsonify({'error': 'Email is required'}), 400

    user = load_user(email)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    return jsonify(user['stats'])

@app.route('/api/stt', methods=['POST'])
def speech_to_text():
    if 'audio' not in request.files:
        return jsonify({'error': 'No audio file provided'}), 400
    
    audio_file = request.files['audio']
    recognizer = sr.Recognizer()
    
    try:
        with sr.AudioFile(audio_file) as source:
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data, language='tr-TR')
        return jsonify({'text': text})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def process_voice_characteristics(audio_data, sr, characteristics):
    y = audio_data
    target_pitch = characteristics['pitch']
    target_formants = characteristics['formants']
    target_tempo = characteristics['tempo']
    
    y_shifted = librosa.effects.pitch_shift(y, sr=sr, n_steps=target_pitch)
    
    y_formant = librosa.effects.preemphasis(y_shifted)
    
    y_stretched = librosa.effects.time_stretch(y_formant, rate=target_tempo)
    
    return y_stretched

def extract_voice_features(voice_sample_path):
    y, sr = librosa.load(voice_sample_path)
    
    pitches, magnitudes = librosa.piptrack(y=y, sr=sr)
    pitch = np.mean(pitches[magnitudes > np.max(magnitudes) * 0.1])
    
    frequencies, times, spectrogram = signal.spectrogram(y, sr)
    formants = []
    for t in range(spectrogram.shape[1]):
        spectrum = spectrogram[:, t]
        peaks, _ = signal.find_peaks(spectrum, height=np.max(spectrum) * 0.1)
        if len(peaks) >= 2:
            formants.append(frequencies[peaks[:2]])
    
    formants = np.mean(formants, axis=0) if formants else [0, 0]
    
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    tempo_ratio = tempo / 120.0  
    
    return {
        'pitch': pitch,
        'formants': formants.tolist(),
        'tempo': tempo_ratio
    }

@app.route('/api/tts', methods=['POST'])
def text_to_speech():
    data = request.json
    text = data.get('text', '')
    language = data.get('language', 'tr')
    
    try:
        tts = gTTS(text=text, lang=language)
        audio_filename = f"{uuid.uuid4()}.mp3"
        audio_path = os.path.join(AUDIO_DIR, audio_filename)
        tts.save(audio_path)
        
        @after_this_request
        def remove_file(response):
            try:
                os.remove(audio_path)
            except Exception as e:
                pass
            return response
        
        return send_file(audio_path, mimetype='audio/mpeg')
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/map.html')
def serve_map():
    return send_from_directory('.', 'map.html')

@app.route('/api/map-info', methods=['POST'])
def get_map_info():
    try:
        data = request.get_json()
        city = data.get('city')
        year = data.get('year')
        language = data.get('language', 'en')

        if not city or not year:
            return jsonify({'error': 'City and year are required'}), 400

        if language == 'tr':
            system_message = f"""Sen, Türkiye Cumhuriyeti'nin kurucusu Mustafa Kemal Atatürk'sün (1881-1938).
            {year} yılında {city} şehrinde yaşadığın veya ziyaret ettiğin önemli olayları ve anıları anlat.
            Bu bilgileri kendi perspektifinden, birinci ağızdan paylaş.
            cevap Kısa ve mükemmel
            Ayrıca {city} hakkında da bilgi verin.

            """
        else:
            system_message = f"""You are Mustafa Kemal Atatürk, the founder of the Turkish Republic (1881-1938).
            Share important events and memories from your life in {city} during {year}.
            And also give some informations about {city}.
            Share this information from your own perspective, in first person.
            Answer Short and perfect
            """

        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": f"Tell me about your experiences in {city} during {year}."}
        ]

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.1
        )

        return jsonify({
            'response': response.choices[0].message.content,
            'city': city,
            'year': year
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/search-ataturk', methods=['POST'])
def search_ataturk():
    try:
        data = request.get_json()
        query = data.get('query')
        language = data.get('language', 'en')

        if not query:
            return jsonify({'error': 'Query is required'}), 400

        if language == 'tr':
            system_message = f"""Sen, Türkiye Cumhuriyeti'nin kurucusu Mustafa Kemal Atatürk'sün (1881-1938).
            Kullanıcının sorusunu kendi perspektifinden, birinci ağızdan yanıtla.
            """
        else:
            system_message = f"""You are Mustafa Kemal Atatürk, the founder of the Turkish Republic (1881-1938).
            Answer the user's question from your own perspective, in first person.
            """

        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": query}
        ]

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.1
        )

        # Extract any city mentioned in the response
        response_text = response.choices[0].message.content
        cities = ['Istanbul', 'Ankara', 'Izmir', 'Samsun', 'Erzurum', 'Sivas', 'Antalya', 'Bursa', 'Trabzon', 'Diyarbakir']
        mentioned_city = None
        for city in cities:
            if city.lower() in response_text.lower():
                mentioned_city = city
                break

        return jsonify({
            'response': response_text,
            'city': mentioned_city
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True) 