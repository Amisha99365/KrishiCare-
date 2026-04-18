import hashlib
import json
import os
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from flask import Flask, jsonify, redirect, request, session

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, 'krishicare.db')
OPENWEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY', 'YOUR_API_KEY')
SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'change-this-secret-key')

app = Flask(__name__, static_folder='.', static_url_path='')
app.secret_key = SECRET_KEY

CROP_WATER_NEEDS = {
    'wheat': 5,
    'rice': 8,
    'maize': 6,
    'cotton': 7,
    'sugarcane': 10
}

SOIL_INFILTRATION_RATES = {
    'sandy': 25,
    'loamy': 15,
    'clay': 5
}

MARKET_BASE_PRICES = {
    'wheat': 1800,
    'rice': 2200,
    'maize': 1600,
    'cotton': 5000,
    'sugarcane': 280,
    'onion': 2200,
    'tomato': 1500,
    'potato': 1200,
    'banana': 1600,
    'mango': 2800
}

LOCATION_MULTIPLIER = {
    'punjab': 1.12,
    'haryana': 1.08,
    'uttar pradesh': 0.98,
    'maharashtra': 0.95,
    'karnataka': 0.92,
    'gujarat': 1.0,
    'default': 1.0
}

QUALITY_MULTIPLIER = {
    'a': 1.15,
    'b': 1.0,
    'c': 0.85
}

SALE_MODE_ADVICE = {
    'wholesale': 'Wholesale buyers move larger quantities quickly with modest margins.',
    'retail': 'Retail outlets pay better for clean, sorted produce but require smaller volumes.',
    'direct': 'Direct consumer sales often give the highest margin if you can manage packaging and transport.',
    'export': 'Export demands premium quality and documentation; choose this for export-grade stock only.'
}

CROP_PREFERENCES = {
    'wheat': {'idealPh': (6.0, 7.5), 'moisture': (20, 40), 'n': 150, 'p': 40, 'k': 150},
    'rice': {'idealPh': (5.5, 6.5), 'moisture': (35, 60), 'n': 180, 'p': 50, 'k': 180},
    'maize': {'idealPh': (5.8, 7.0), 'moisture': (25, 45), 'n': 160, 'p': 45, 'k': 160},
    'cotton': {'idealPh': (6.0, 7.5), 'moisture': (20, 35), 'n': 120, 'p': 30, 'k': 160},
    'sugarcane': {'idealPh': (6.0, 8.0), 'moisture': (30, 50), 'n': 200, 'p': 60, 'k': 200},
    'vegetables': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 140, 'p': 50, 'k': 140},
    'barley': {'idealPh': (6.0, 7.5), 'moisture': (20, 40), 'n': 140, 'p': 35, 'k': 140},
    'oats': {'idealPh': (5.5, 7.0), 'moisture': (25, 45), 'n': 130, 'p': 40, 'k': 130},
    'soybean': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 160, 'p': 45, 'k': 160},
    'potato': {'idealPh': (5.0, 6.5), 'moisture': (30, 50), 'n': 150, 'p': 50, 'k': 200},
    'tomato': {'idealPh': (6.0, 6.8), 'moisture': (25, 45), 'n': 120, 'p': 40, 'k': 180},
    'onion': {'idealPh': (6.0, 7.0), 'moisture': (20, 40), 'n': 100, 'p': 30, 'k': 120},
    'pulses': {'idealPh': (6.0, 7.5), 'moisture': (20, 40), 'n': 20, 'p': 40, 'k': 20},
    'fruits': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 100, 'p': 30, 'k': 150},
    'millet': {'idealPh': (5.5, 7.0), 'moisture': (20, 40), 'n': 80, 'p': 30, 'k': 40},
    'sorghum': {'idealPh': (5.5, 7.5), 'moisture': (20, 40), 'n': 100, 'p': 40, 'k': 50},
    'groundnut': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 20, 'p': 40, 'k': 80},
    'sesame': {'idealPh': (6.0, 7.5), 'moisture': (20, 40), 'n': 60, 'p': 30, 'k': 40},
    'mustard': {'idealPh': (6.0, 7.5), 'moisture': (20, 40), 'n': 120, 'p': 40, 'k': 50},
    'sunflower': {'idealPh': (6.0, 7.5), 'moisture': (25, 45), 'n': 100, 'p': 40, 'k': 150},
    'chickpea': {'idealPh': (6.0, 7.5), 'moisture': (20, 40), 'n': 20, 'p': 40, 'k': 20},
    'pigeonpea': {'idealPh': (6.0, 7.5), 'moisture': (20, 40), 'n': 20, 'p': 40, 'k': 20},
    'lentil': {'idealPh': (6.0, 7.5), 'moisture': (20, 40), 'n': 20, 'p': 40, 'k': 20},
    'peas': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 20, 'p': 40, 'k': 20},
    'beans': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 20, 'p': 40, 'k': 20},
    'cabbage': {'idealPh': (6.0, 7.0), 'moisture': (30, 50), 'n': 150, 'p': 50, 'k': 200},
    'cauliflower': {'idealPh': (6.0, 7.0), 'moisture': (30, 50), 'n': 150, 'p': 50, 'k': 200},
    'spinach': {'idealPh': (6.0, 7.5), 'moisture': (25, 45), 'n': 120, 'p': 40, 'k': 150},
    'carrot': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 100, 'p': 40, 'k': 150},
    'beetroot': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 100, 'p': 40, 'k': 150},
    'garlic': {'idealPh': (6.0, 7.0), 'moisture': (20, 40), 'n': 100, 'p': 40, 'k': 120},
    'ginger': {'idealPh': (5.5, 6.5), 'moisture': (30, 50), 'n': 100, 'p': 40, 'k': 150},
    'turmeric': {'idealPh': (5.5, 7.0), 'moisture': (30, 50), 'n': 120, 'p': 40, 'k': 150},
    'pepper': {'idealPh': (5.5, 6.5), 'moisture': (25, 45), 'n': 100, 'p': 40, 'k': 150},
    'other': {'idealPh': (6.0, 7.0), 'moisture': (25, 45), 'n': 120, 'p': 40, 'k': 120}
}

CATEGORY_RULES = [
    {'name': 'fertilizer', 'keywords': ['fertilizer', 'fertiliser', 'khad', 'manure', 'nitrogen', 'phosphorus', 'potash', 'npk'], 'response_key': 'fertilizer'},
    {'name': 'irrigation', 'keywords': ['water', 'pani', 'irrigation', 'drip', 'sprinkler', 'rain', 'watering'], 'response_key': 'irrigation'},
    {'name': 'pest', 'keywords': ['pest', 'keet', 'insect', 'pesticide', 'disease', 'fungus', 'maggot', 'aphid', 'borer', 'worm'], 'response_key': 'pest'},
    {'name': 'crop', 'keywords': ['wheat', 'rice', 'maize', 'corn', 'cotton', 'sugarcane', 'mango', 'banana', 'vegetable', 'onion', 'tomato', 'potato', 'pulse'], 'response_key': 'crop'},
    {'name': 'soil', 'keywords': ['soil', 'mitti', 'ph', 'moisture', 'nitrogen', 'phosphorus', 'potassium', 'organic'], 'response_key': 'soil'},
    {'name': 'harvest', 'keywords': ['harvest', 'katayi', 'cut', 'maturity', 'yield', 'productivity'], 'response_key': 'harvest'},
    {'name': 'market', 'keywords': ['market', 'price', 'bazaar', 'daam', 'sell', 'purchase', 'mandi', 'rate'], 'response_key': 'market'},
    {'name': 'weather', 'keywords': ['weather', 'mausam', 'temperature', 'heat', 'cold', 'rain', 'storm', 'hail', 'humidity'], 'response_key': 'weather'},
    {'name': 'seed', 'keywords': ['seed', 'beeja', 'variety', 'hybrid', 'sowing', 'planting', 'seeding'], 'response_key': 'seed'},
    {'name': 'storage', 'keywords': ['storage', 'bhandaran', 'cold storage', 'preserve', 'shelf life', 'store'], 'response_key': 'storage'},
    {'name': 'organic', 'keywords': ['organic', 'bio', 'natural', 'vermicompost', 'cow dung', 'gypsum'], 'response_key': 'organic'},
    {'name': 'livestock', 'keywords': ['cow', 'buffalo', 'goat', 'poultry', 'animal', 'dairy'], 'response_key': 'livestock'}
]

RESPONSES = {
    'english': {
        'fertilizer': 'For fertilizer, use NPK based on crop need: nitrogen for leafy growth, phosphorus for roots, and potassium for grain and fruit. Apply according to soil test recommendations.',
        'irrigation': 'Irrigate based on crop stage and soil moisture. Use drip irrigation for water efficiency and avoid overwatering to reduce root rot risk.',
        'pest': 'For pests and diseases, first identify the problem. Use targeted pesticide treatment, neem oil, or biocontrol, and practice crop rotation.',
        'crop': 'Select crop varieties suited to your region. Choose high-yield seeds and follow recommended spacing, fertilization, and irrigation.',
        'soil': 'Soil health depends on pH, nutrients, and texture. Test your soil and add lime for acidity or gypsum for alkalinity and balance N-P-K nutrients.',
        'harvest': 'Harvest when the crop reaches maturity and moisture levels are appropriate. Dry and store produce properly to preserve quality.',
        'market': 'For market price, sell when demand is high and quality is good. Check local mandi rates and consider wholesale or direct sales depending on volume.',
        'weather': 'Monitor weather forecasts closely. Delay spraying before rain and avoid transplanting during extreme heat or cold.',
        'seed': 'Choose certified seeds of the right variety for your climate and soil. Use quality seed treatment before sowing.',
        'storage': 'Store crops in dry, cool, and ventilated conditions. Use good packaging and protect from pests, moisture, and heat.',
        'organic': 'Organic farming uses compost, vermicompost, and natural pest control. Maintain soil fertility with green manure and organics.',
        'livestock': 'Manage livestock with clean housing, balanced feed, and regular vaccinations. Keep water and bedding clean.',
        'all_questions': '🌾 **All Agriculture & Farming Questions You Can Ask:**\n\n🧪 **Soil Analysis Questions:**\n• How to test soil pH?\n• What is ideal soil moisture for crops?\n• How much nitrogen does my soil need?\n• How to improve soil fertility?\n• What causes soil acidity?\n• How to balance N-P-K nutrients?\n\n🌱 **Fertilizer & Nutrition Questions:**\n• What fertilizer should I use for wheat?\n• How much nitrogen for leafy vegetables?\n• When to apply phosphorus fertilizer?\n• How to use organic manure?\n• What is the best NPK ratio?\n• How to apply vermicompost?\n\n💧 **Irrigation & Water Management Questions:**\n• When to irrigate wheat?\n• How much water for rice?\n• Which irrigation method is best for cotton?\n• How to use drip irrigation?\n• What is rainwater harvesting?\n• How to prevent overwatering?\n\n🐛 **Pest & Disease Control Questions:**\n• How to control aphids in vegetables?\n• What causes blast disease in rice?\n• How to identify fungal infections?\n• Which pesticide for stem borer?\n• How to prevent bacterial wilt?\n• What are symptoms of late blight?\n\n🌾 **Crop Cultivation Questions:**\n• How to sow wheat seeds?\n• When to plant tomatoes?\n• What is the best spacing for maize?\n• How to prepare land for sugarcane?\n• Which variety of rice is best?\n• How to manage hybrid seeds?\n\n🚜 **Harvest & Post-Harvest Questions:**\n• When to harvest wheat?\n• How to increase yield of cotton?\n• What is harvest timing for mango?\n• How to dry harvested crops?\n• How to reduce post-harvest losses?\n• What is cold storage?\n\n💰 **Market & Price Questions:**\n• What is the market price of wheat?\n• How to sell vegetables?\n• What are mandi rates?\n• When to sell crops?\n• How to get government subsidy?\n• What is crop insurance?\n\n🌤️ **Weather & Climate Questions:**\n• How does weather affect crops?\n• What to do during hail storms?\n• How to protect crops from heat?\n• When to delay spraying?\n• How to manage climate change?\n• What is weather forecast for farming?\n\n🐄 **Livestock & Animal Husbandry Questions:**\n• How to manage dairy cows?\n• What feed for poultry?\n• How to vaccinate livestock?\n• How to maintain clean housing?\n• What are common animal diseases?\n• How to improve milk production?\n\n📋 **Additional Topics:**\n• Farm mechanization and equipment\n• Government schemes and subsidies\n• Organic farming practices\n• Sustainable agriculture\n• Climate-smart farming\n• Value addition and processing\n• Farm business management\n• Agricultural insurance\n• Seed technology and varieties\n• Soil conservation techniques\n\n💡 **Tip:** You can ask me any of these questions or describe your farming problem, and I\'ll provide helpful advice!'
    },
    'hinglish': {
        'fertilizer': 'Khad ka istemal crop ke hisaab se karein. Nitrogen patton ke liye, phosphorus jad ke liye aur potassium phal aur dane ke liye. Soil test ke hisaab se apply karein.',
        'irrigation': 'Paani dene ka samay crop stage aur mitti ke moisture par nirbhar karta hai. Drip irrigation water bachata hai aur overwatering se bachaata hai.',
        'pest': 'Pest ya disease pehle pehchaan karein. Targeted pesticide, neem oil ya biocontrol ka istemal karein, aur crop rotation karein.',
        'crop': 'Apne kshetra ke liye sahi crop variety chunein. High-yield beej lein aur sahi distance, khad aur paani ka dhyaan rakhein.',
        'soil': 'Mitti ki sehat pH, nutrients aur texture par depend karti hai. Soil test karein aur acidity mein lime, alkalinity mein gypsum use karein.',
        'harvest': 'Kheti tab katni chahiye jab crop mature ho aur moisture sahi ho. Achhi tarah sukhayein aur store karein taaki quality bani rahe.',
        'market': 'Bazar daam check karein. Jab demand achhi ho aur quality acchi ho tab bechna behtar hai. Wholesale ya direct sale crop quantity ke hisaab se chunen.',
        'weather': 'Mausam ka forecast dekhte rahen. Baarish se pehle spray na karein aur tez garmi ya thand mein transplanting se bachen.',
        'seed': 'Certified seed lein jo aapke climate aur mitti ke liye ho. Beej boyaane se pehle seed treatment zaroor karein.',
        'storage': 'Fasal ko dry, thanda aur hawa daar jagah par rakhein. Pest, moisture aur garmi se bachayein.',
        'organic': 'Organic kheti mein compost, vermicompost aur natural pest control use hota hai. Green manure aur organic matter se mitti ki fertility badhayein.',
        'livestock': 'Livestock ko saaf awaas, balanced chara aur tikaav se manage karein. Pani aur bedding saaf rakhein.',
        'all_questions': '🌾 **सभी कृषि और खेती के सवाल जो आप पूछ सकते हैं:**\n\n🧪 **मिट्टी विश्लेषण के सवाल:**\n• मिट्टी का pH कैसे जांचें?\n• फसलों के लिए आदर्श मिट्टी की नमी क्या है?\n• मेरी मिट्टी को कितना नाइट्रोजन चाहिए?\n• मिट्टी की उर्वरता कैसे सुधारें?\n• मिट्टी की अम्लता का कारण क्या है?\n• N-P-K पोषक तत्वों को कैसे संतुलित करें?\n\n🌱 **खाद और पोषण के सवाल:**\n• गेहूं के लिए कौन सा खाद इस्तेमाल करना चाहिए?\n• पत्तेदार सब्जियों के लिए कितना नाइट्रोजन?\n• फास्फोरस खाद कब डालें?\n• जैविक खाद कैसे इस्तेमाल करें?\n• सबसे अच्छा NPK अनुपात क्या है?\n• वर्मी कंपोस्ट कैसे डालें?\n\n💧 **सिंचाई और पानी प्रबंधन के सवाल:**\n• गेहूं को कब सिंचाई करें?\n• धान के लिए कितना पानी?\n• कपास के लिए कौन सी सिंचाई विधि सबसे अच्छी है?\n• ड्रिप सिंचाई कैसे इस्तेमाल करें?\n• वर्षा जल संचयन क्या है?\n• अधिक पानी देने से कैसे बचें?\n\n🐛 **कीट और रोग नियंत्रण के सवाल:**\n• सब्जियों में एफिड्स को कैसे नियंत्रित करें?\n• धान में ब्लास्ट रोग का कारण क्या है?\n• फंगल संक्रमण कैसे पहचानें?\n• स्टेम बोरर के लिए कौन सा कीटनाशक?\n• बैक्टीरियल विल्ट से कैसे बचें?\n• लेट ब्लाइट के लक्षण क्या हैं?\n\n🌾 **फसल खेती के सवाल:**\n• गेहूं के बीज कैसे बोएं?\n• टमाटर कब लगाएं?\n• मक्का के लिए सबसे अच्छी दूरी क्या है?\n• गन्ने के लिए जमीन कैसे तैयार करें?\n• धान की कौन सी किस्म सबसे अच्छी है?\n• हाइब्रिड बीज कैसे प्रबंधित करें?\n\n🚜 **कटाई और कटाई के बाद के सवाल:**\n• गेहूं कब काटें?\n• कपास की उपज कैसे बढ़ाएं?\n• आम की कटाई का समय क्या है?\n• कटी हुई फसलों को कैसे सुखाएं?\n• कटाई के बाद की हानि कैसे कम करें?\n• कोल्ड स्टोरेज क्या है?\n\n💰 **बाजार और मूल्य के सवाल:**\n• गेहूं का बाजार मूल्य क्या है?\n• सब्जियां कैसे बेचें?\n• मंडी दरें क्या हैं?\n• फसल कब बेचें?\n• सरकारी सब्सिडी कैसे प्राप्त करें?\n• फसल बीमा क्या है?\n\n🌤️ **मौसम और जलवायु के सवाल:**\n• मौसम फसलों को कैसे प्रभावित करता है?\n• ओलों के दौरान क्या करें?\n• गर्मी से फसलों की रक्षा कैसे करें?\n• स्प्रे कब देरी करें?\n• जलवायु परिवर्तन का प्रबंधन कैसे करें?\n• खेती के लिए मौसम पूर्वानुमान क्या है?\n\n🐄 **पशुधन और पशु पालन के सवाल:**\n• दूध देने वाली गायों का प्रबंधन कैसे करें?\n• मुर्गी पालन के लिए क्या चारा?\n• पशुओं को टीकाकरण कैसे करें?\n• साफ आवास कैसे बनाए रखें?\n• सामान्य पशु रोग क्या हैं?\n• दूध उत्पादन कैसे बढ़ाएं?\n\n📋 **अतिरिक्त विषय:**\n• कृषि यंत्रीकरण और उपकरण\n• सरकारी योजनाएं और सब्सिडी\n• जैविक खेती की पद्धतियां\n• टिकाऊ कृषि\n• जलवायु-स्मार्ट खेती\n• मूल्य संवर्धन और प्रसंस्करण\n• कृषि व्यवसाय प्रबंधन\n• कृषि बीमा\n• बीज प्रौद्योगिकी और किस्में\n• मिट्टी संरक्षण तकनीकें\n\n💡 **सलाह:** आप इनमें से कोई भी सवाल पूछ सकते हैं या अपनी खेती की समस्या बताएं, और मैं सहायक सलाह दूंगा!'
    }
}

FAQ_TEMPLATES = [
    'How to', 'How do I', 'How can I', 'What is the best way to', 'When should I', 'Which is the best', 'Why is', 'What causes', 'How much', 'Do I need', 'Can I', 'Should I',
    'What should I do if', 'Which type of', 'How often should I', 'What fertilizer should I use for', 'What is the ideal', 'How to protect', 'How to control', 'How to improve',
    'What is the right time for', 'Which crop is best for', 'How to increase yield of', 'How to store', 'How to sell', 'What is the market price of', 'How to treat',
    'How to prepare land for', 'When to irrigate', 'How to identify', 'How to manage', 'What precautions to take for', 'What is the recommended dose of', 'How much water for', 'When to sow',
    'How to prepare nursery for', 'What are symptoms of', 'How to prevent', 'How to reduce', 'What are common pests of', 'How to improve soil for', 'Which irrigation method is best for',
    'What are signs of', 'How to check', 'How to increase resistance against', 'What is the difference between', 'How to choose', 'How to plan', 'What documents are required for',
    'How to apply for', 'What government schemes support', 'What is the benefit of', 'How to maintain', 'How to store seed for', 'How to detect', 'What is the safest pesticide for',
    'How to estimate cost of', 'How to protect crop from', 'What should I do before', 'How to maintain crop health during', 'How to manage weeds in', 'What is the harvest window for',
    'How to dry', 'When to apply', 'How to enrich soil with', 'What is the best practice for', 'How to monitor', 'How to improve drainage for', 'What is the ideal spacing for',
    'How to time', 'How to respond to', 'How to choose seed variety for', 'How to conserve', 'How to interpret soil test for', 'How to store vegetables after', 'How to prepare crop for',
    'What rotation works with', 'How to increase organic matter in', 'How to reduce labor cost for', 'How to forecast market for', 'How to protect harvest from', 'How to reduce post-harvest losses for'
]

FAQ_TOPICS = [
    'wheat', 'rice', 'maize', 'corn', 'cotton', 'sugarcane', 'pulses', 'oilseeds', 'vegetables', 'fruits', 'mango', 'banana', 'onion', 'tomato', 'potato', 'chillies',
    'groundnut', 'mustard', 'soybean', 'sunflower', 'barley', 'sugar beet', 'paddy', 'hybrid seeds', 'organic manure', 'vermicompost', 'compost', 'cow dung', 'soil pH',
    'soil moisture', 'nitrogen', 'phosphorus', 'potassium', 'soil fertility', 'drip irrigation', 'sprinkler irrigation', 'rainwater harvesting', 'pest control',
    'disease management', 'fungal infection', 'bacterial wilt', 'viral disease', 'insect pest', 'aphids', 'borers', 'armyworm', 'stem borer', 'whitefly', 'thrips', 'blast',
    'late blight', 'leaf spot', 'powdery mildew', 'rust', 'storage pest', 'cold storage', 'warehousing', 'market price', 'mandi rate', 'government subsidy', 'crop insurance',
    'harvest timing', 'seed treatment', 'nursery management', 'crop rotation', 'weed management', 'mulch', 'green manure', 'cover crop', 'post-harvest loss', 'food safety',
    'irrigation scheduling', 'fertilizer application', 'soil test', 'land preparation', 'nursery bed', 'transplanting', 'fertilization schedule', 'pest scouting', 'yield estimation',
    'market demand', 'farm mechanization', 'tractor', 'water management', 'climate change', 'weather forecast', 'farm labour', 'financial planning', 'seed variety',
    'harvest method', 'seed germination', 'crop health', 'seed storage'
]

FAQ_QUESTIONS = [
    f"{template} {topic}?" for template in FAQ_TEMPLATES for topic in FAQ_TOPICS
]

FAQ_QUESTION_COUNT = len(FAQ_QUESTIONS)

AGRICULTURE_KEYWORDS = set(
    keyword.lower() for rule in CATEGORY_RULES for keyword in rule['keywords']
).union(topic.lower() for topic in FAQ_TOPICS)


def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def init_db():
    if os.path.exists(DATABASE_PATH):
        return
    with get_db_connection() as conn:
        conn.execute(
            '''
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT,
                phone TEXT NOT NULL UNIQUE,
                aadhar TEXT,
                age INTEGER,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            '''
        )
        conn.execute(
            '''
            CREATE TABLE request_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                category TEXT NOT NULL,
                request_payload TEXT NOT NULL,
                response_payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            '''
        )
        conn.commit()


def create_user(first_name, last_name, phone, aadhar, age, password):
    hashed = hash_password(password)
    created_at = datetime.utcnow().isoformat()
    with get_db_connection() as conn:
        conn.execute(
            '''INSERT INTO users (first_name, last_name, phone, aadhar, age, password_hash, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (first_name, last_name, phone, aadhar, age, hashed, created_at)
        )
        conn.commit()


def get_user_by_phone(phone):
    with get_db_connection() as conn:
        row = conn.execute('SELECT * FROM users WHERE phone = ?', (phone,)).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id):
    with get_db_connection() as conn:
        row = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        return dict(row) if row else None


def update_user_password(phone, new_password):
    hashed = hash_password(new_password)
    with get_db_connection() as conn:
        conn.execute('UPDATE users SET password_hash = ? WHERE phone = ?', (hashed, phone))
        conn.commit()


def log_request(user_id, category, request_payload, response_payload):
    with get_db_connection() as conn:
        conn.execute(
            '''INSERT INTO request_logs (user_id, category, request_payload, response_payload, created_at)
               VALUES (?, ?, ?, ?, ?)''',
            (user_id, category, json.dumps(request_payload), json.dumps(response_payload), datetime.utcnow().isoformat())
        )
        conn.commit()


def normalize_location(value):
    return value.strip().lower() if isinstance(value, str) and value.strip() else 'default'


def fetch_weather_data(city):
    if OPENWEATHER_API_KEY == 'YOUR_API_KEY':
        return {
            'temp': 28.5,
            'humidity': 62,
            'wind': 3.1,
            'condition': 'partly cloudy',
            'pressure': 1018,
            'source': 'simulated'
        }
    query = urllib.parse.quote(city)
    url = f'https://api.openweathermap.org/data/2.5/weather?q={query}&units=metric&appid={OPENWEATHER_API_KEY}'
    req = urllib.request.Request(url, headers={'User-Agent': 'KrishiCare/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            if resp.status != 200:
                raise RuntimeError('Weather API returned an error')
            data = json.loads(resp.read().decode('utf-8'))
            return {
                'temp': data['main']['temp'],
                'humidity': data['main']['humidity'],
                'wind': data['wind']['speed'],
                'condition': data['weather'][0]['description'],
                'pressure': data['main']['pressure'],
                'source': 'openweathermap'
            }
    except (urllib.error.URLError, ValueError, KeyError) as exc:
        raise RuntimeError('Unable to retrieve weather data') from exc


def get_weather_advice(crop, temp, humidity, condition):
    if temp >= 30:
        bucket = 'heat'
    elif temp <= 15:
        bucket = 'cold'
    else:
        bucket = 'moderate'

    advice_map = {
        'wheat': {
            'cold': 'Cold nights can reduce disease risk and help wheat fill grains. Avoid heavy irrigation during cold spells.',
            'heat': 'High temperatures near maturity may reduce grain quality. Keep soil moisture even and avoid water stress.',
            'moderate': 'Wheat is growing under moderate conditions. Maintain good irrigation and check for pests.'
        },
        'rice': {
            'cold': 'Rice prefers warm, humid conditions. Protect young plants from sudden drops by using mulch or shade netting.',
            'heat': 'Hot dry weather can increase irrigation demand. Ensure standing water or frequent irrigation when dry.',
            'moderate': 'Rice is doing well. Keep paddy fields shallow and monitor water levels.'
        },
        'maize': {
            'cold': 'Cold weather slows maize growth. Delay sowing if frost is possible and keep the soil warm.',
            'heat': 'Hot conditions increase evapotranspiration. Maintain good moisture and avoid planting during heat waves.',
            'moderate': 'Maize is in good weather. Keep the crop well watered and watch for diseases.'
        },
        'cotton': {
            'cold': 'Cotton is sensitive to cold. Protect new shoots from cold snaps and avoid planting when low temperatures persist.',
            'heat': 'Cotton tolerates heat but needs moisture. Use drip irrigation to keep soil evenly moist during hot periods.',
            'moderate': 'Cotton is in stable weather. Maintain regular irrigation and nutrient supply.'
        },
        'vegetables': {
            'cold': 'Many vegetables suffer in cold weather. Use row covers or plastic tunnels for frost protection.',
            'heat': 'Vegetables can wilt quickly in heat. Provide shade, mulching, and frequent light irrigation.',
            'moderate': 'Vegetables are in healthy weather. Keep soil moisture balanced and watch for pests.'
        }
    }
    advice = advice_map.get(crop, advice_map['vegetables']).get(bucket)
    if humidity < 40:
        advice += ' Low humidity means extra irrigation may be needed and disease pressure is lower.'
    elif humidity > 80:
        advice += ' High humidity can increase disease risk, so inspect foliage carefully.'
    if any(token in condition.lower() for token in ['rain', 'drizzle', 'shower', 'storm']):
        advice += ' Rain or showers may delay spraying, so plan field operations carefully.'
    return advice


def match_chat_category(text):
    lower = text.lower()
    for rule in CATEGORY_RULES:
        if any(keyword in lower for keyword in rule['keywords']):
            return rule
    return None


def get_chat_response(text, language='english'):
    greetings = {
        'hi': 'hi',
        'hello': 'hi',
        'hey': 'hi',
        'namaste': 'namaste',
        'good morning': 'good morning',
        'good afternoon': 'good afternoon',
        'good evening': 'good evening'
    }
    greeting_response = {
        'english': {
            'hi': 'Hello! How can I help with your farming question today?',
            'namaste': 'Namaste! How can I assist you with farming?',
            'default': 'Hello farmer! Ask me anything about agriculture.'
        },
        'hinglish': {
            'hi': 'Hello! Kaise madad kar sakta hoon aapki kheti mein?',
            'namaste': 'Namaste! Aapke kheti ke sawalon mein madad karoon?',
            'default': 'Hello kisan bhai, aap agriculture ke sawaal pooch sakte hain.'
        }
    }

    lower = text.lower()
    normalized_text = re.sub(r'[^a-z0-9 ]+', ' ', lower)

    # Check for requests to show all questions
    all_questions_keywords = ['all questions', 'list all', 'show all', 'all agriculture questions', 'sabhi sawal', 'saare sawal', 'sabh agriculture sawal']
    if any(keyword in lower for keyword in all_questions_keywords):
        return RESPONSES.get(language, RESPONSES['english']).get('all_questions', 'I can help with agriculture questions.')

    for token, normalized in greetings.items():
        if token in lower:
            return greeting_response.get(language, greeting_response['english']).get(normalized, greeting_response[language]['default'])
    category = match_chat_category(text)
    if category:
        return RESPONSES.get(language, RESPONSES['english']).get(category['response_key'], 'I can help with agriculture questions.')

    if any(question.lower().rstrip('?') in lower for question in FAQ_QUESTIONS):
        response_key = category['response_key'] if category else 'crop'
        return RESPONSES.get(language, RESPONSES['english']).get(response_key, 'I can help with agriculture questions.')

    if any(keyword in normalized_text for keyword in AGRICULTURE_KEYWORDS):
        return RESPONSES.get(language, RESPONSES['english']).get('crop', 'I can help with agriculture questions.')

    if language == 'hinglish':
        return 'Yeh invalid question hai. Main sirf agriculture-related sawalon ka jawab de sakta hoon.'
    return 'Invalid question. I can answer only agriculture-related questions.'


@app.route('/')
def home():
    return redirect('/login.html')


@app.route('/<path:filename>', methods=['GET', 'POST'])
def serve_static(filename):
    if not filename.endswith('.html'):
        filename += '.html'
    file_path = os.path.join(BASE_DIR, filename)
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return 'File not found', 404


@app.route('/forgot-password')
@app.route('/forgot-password.html')
def forgot_password_page():
    try:
        file_path = os.path.join(BASE_DIR, 'forgot-password.html')
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return 'Page not found', 404


@app.route('/terms')
def terms_page():
    try:
        with open('terms.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return 'Page not found', 404


@app.route('/privacy')
def privacy_page():
    try:
        with open('privacy.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return 'Page not found', 404


@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json() or {}
    first_name = (data.get('firstName') or '').strip()
    last_name = (data.get('lastName') or '').strip()
    phone = (data.get('phone') or '').strip()
    aadhar = (data.get('aadhar') or '').strip()
    age = data.get('age')
    password = (data.get('password') or '').strip()
    terms = data.get('terms')

    if not first_name or not phone or not password or not age:
        return jsonify({'message': 'Missing required registration fields.'}), 400
    if not terms:
        return jsonify({'message': 'You must agree to the Terms and Privacy Policy.'}), 400
    if not phone.isdigit() or len(phone) != 10:
        return jsonify({'message': 'Please enter a valid 10-digit mobile number.'}), 400
    if get_user_by_phone(phone):
        return jsonify({'message': 'A user with that mobile number already exists.'}), 400
    try:
        create_user(first_name, last_name, phone, aadhar, int(age), password)
    except sqlite3.IntegrityError:
        return jsonify({'message': 'A user with that mobile number already exists.'}), 400
    return jsonify({'message': 'Registration successful.'})


@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json() or {}
    phone = (data.get('phone') or '').strip()
    password = (data.get('password') or '').strip()
    if not phone or not password:
        return jsonify({'message': 'Mobile number and password are required.'}), 400
    user = get_user_by_phone(phone)
    if not user or user['password_hash'] != hash_password(password):
        return jsonify({'message': 'Invalid mobile number or password.'}), 401
    session['user_id'] = user['id']
    return jsonify({'user': {
        'firstName': user['first_name'],
        'lastName': user['last_name'],
        'phone': user['phone'],
        'aadhar': user['aadhar'] or 'Not available',
        'age': user['age']
    }})


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        phone = (request.form.get('mobile') or '').strip()
        password = (request.form.get('password') or '').strip()
        if not phone or not password:
            return redirect('/login.html?error=Mobile number and password are required.')
        user = get_user_by_phone(phone)
        if not user or user['password_hash'] != hash_password(password):
            return redirect('/login.html?error=Invalid mobile number or password.')
        session['user_id'] = user['id']
        return redirect('/dashboard.html')
    return redirect('/login.html')


@app.route('/api/forgot-password', methods=['POST'])
def api_forgot_password():
    data = request.get_json() or {}
    phone = (data.get('phone') or '').strip()
    new_password = (data.get('password') or '').strip()
    if not phone or not new_password:
        return jsonify({'message': 'Mobile number and new password are required.'}), 400
    if not phone.isdigit() or len(phone) != 10:
        return jsonify({'message': 'Please enter a valid 10-digit mobile number.'}), 400
    if len(new_password) < 8:
        return jsonify({'message': 'Password must be at least 8 characters long.'}), 400
    user = get_user_by_phone(phone)
    if not user:
        return jsonify({'message': 'User not found with that mobile number.'}), 404
    update_user_password(phone, new_password)
    return jsonify({'message': 'Password updated successfully. Please log in with your new password.'})


@app.route('/api/session', methods=['GET'])
def api_session():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'message': 'Not authenticated.'}), 401
    user = get_user_by_id(user_id)
    if not user:
        return jsonify({'message': 'User not found.'}), 404
    return jsonify({'user': {
        'firstName': user['first_name'],
        'lastName': user['last_name'],
        'phone': user['phone'],
        'aadhar': user['aadhar'] or 'Not available',
        'age': user['age']
    }})


@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.pop('user_id', None)
    return jsonify({'message': 'Logged out successfully.'})


@app.route('/api/irrigation', methods=['POST'])
def api_irrigation():
    data = request.get_json() or {}
    location = (data.get('location') or '').strip()
    crop = (data.get('crop') or '').strip().lower()
    soil = (data.get('soil') or '').strip().lower()
    field_size = float(data.get('fieldSize') or 0)
    if not location or crop not in CROP_WATER_NEEDS or soil not in SOIL_INFILTRATION_RATES or field_size <= 0:
        return jsonify({'message': 'Please provide valid irrigation inputs.'}), 400
    try:
        weather = fetch_weather_data(location)
    except RuntimeError:
        weather = {'temp': 28.5, 'humidity': 60, 'wind': 2.8, 'condition': 'partly cloudy', 'pressure': 1016, 'source': 'simulated'}
    crop_need = CROP_WATER_NEEDS[crop]
    soil_rate = SOIL_INFILTRATION_RATES[soil]
    temp = weather['temp']
    humidity = weather['humidity']
    wind = weather['wind']
    et = max(0, (0.408 * (temp + 17.8) * (1 - humidity / 100.0) * (wind + 0.34) / (temp + 273.0)) * 0.8)
    total_water = max(0, crop_need - et) * field_size * 1000
    irrigation_hours = total_water / (soil_rate * 60) if soil_rate > 0 else 0
    payload = {
        'location': location,
        'crop': crop,
        'soil': soil,
        'fieldSize': field_size,
        'weather': weather,
        'evapotranspiration': round(et, 2),
        'recommendedWaterLiters': round(total_water, 0),
        'recommendedHours': round(irrigation_hours, 1)
    }
    log_request(session.get('user_id'), 'irrigation', data, payload)
    return jsonify(payload)


@app.route('/api/market', methods=['POST'])
def api_market():
    data = request.get_json() or {}
    crop = (data.get('crop') or '').strip().lower()
    location = normalize_location(data.get('location') or '')
    if not crop or crop not in MARKET_BASE_PRICES or not location:
        return jsonify({'message': 'Please provide valid market inputs.'}), 400
    base_price = MARKET_BASE_PRICES[crop]
    multiplier = LOCATION_MULTIPLIER.get(location, LOCATION_MULTIPLIER['default'])
    current_price = int(round(base_price * multiplier * (0.95 + (hash(location + crop) % 10) / 100)))
    trend = 'up' if hash(crop + location) % 2 == 0 else 'down'
    trend_percent = round(1.5 + (hash(location + crop + 'trend') % 50) / 10.0, 1)
    payload = {
        'crop': crop,
        'location': location,
        'currentPrice': current_price,
        'trend': trend,
        'trendPercent': trend_percent,
        'insight': 'Prices are ' + ('increasing' if trend == 'up' else 'decreasing') + ' based on local demand and supply.'
    }
    log_request(session.get('user_id'), 'market', data, payload)
    return jsonify(payload)


@app.route('/api/marketplace', methods=['POST'])
def api_marketplace():
    data = request.get_json() or {}
    product = (data.get('product') or '').strip().lower()
    quantity = float(data.get('quantity') or 0)
    quality = (data.get('quality') or '').strip().lower()
    location = normalize_location(data.get('location') or '')
    sell_mode = (data.get('sellMode') or '').strip().lower()
    if not product or quantity <= 0 or quality not in QUALITY_MULTIPLIER or not location or sell_mode not in SALE_MODE_ADVICE:
        return jsonify({'message': 'Please provide valid marketplace inputs.'}), 400
    base_price = MARKET_BASE_PRICES.get(product, 1500)
    final_price = int(round(base_price * LOCATION_MULTIPLIER.get(location, 1.0) * QUALITY_MULTIPLIER[quality]))
    estimated_revenue = int(round(final_price * quantity / 100))
    payload = {
        'product': product,
        'quantity': quantity,
        'quality': quality,
        'location': location,
        'sellMode': sell_mode,
        'recommendedPrice': final_price,
        'estimatedRevenue': estimated_revenue,
        'recommendation': SALE_MODE_ADVICE[sell_mode]
    }
    log_request(session.get('user_id'), 'marketplace', data, payload)
    return jsonify(payload)


@app.route('/api/soil', methods=['POST'])
def api_soil():
    data = request.get_json() or {}
    ph = float(data.get('ph') or 0)
    moisture = int(data.get('moisture') or -1)
    nitrogen = int(data.get('nitrogen') or -1)
    phosphorus = int(data.get('phosphorus') or -1)
    potassium = int(data.get('potassium') or -1)
    crop_type = (data.get('cropType') or '').strip().lower()
    if ph <= 0 or moisture < 0 or nitrogen < 0 or phosphorus < 0 or potassium < 0 or not crop_type:
        return jsonify({'message': 'Please provide valid soil inputs.'}), 400
    prefs = CROP_PREFERENCES.get(crop_type, CROP_PREFERENCES['other'])
    ph_level = 'optimal' if prefs['idealPh'][0] <= ph <= prefs['idealPh'][1] else 'low' if ph < prefs['idealPh'][0] else 'high'
    moisture_level = 'optimal' if prefs['moisture'][0] <= moisture <= prefs['moisture'][1] else 'dry' if moisture < prefs['moisture'][0] else 'wet'
    n_level = 'optimal' if prefs['n'] <= nitrogen <= prefs['n'] * 1.4 else 'low' if nitrogen < prefs['n'] else 'high'
    p_level = 'optimal' if prefs['p'] <= phosphorus <= prefs['p'] * 1.4 else 'low' if phosphorus < prefs['p'] else 'high'
    k_level = 'optimal' if prefs['k'] <= potassium <= prefs['k'] * 1.4 else 'low' if potassium < prefs['k'] else 'high'
    advice = []
    if ph_level != 'optimal':
        advice.append(f'Soil pH is {ph_level} for {crop_type}.')
    if moisture_level != 'optimal':
        advice.append(f'Soil moisture is {moisture_level}; adjust irrigation accordingly.')
    if n_level != 'optimal':
        advice.append(f'Nitrogen is {n_level}; use suitable N-based fertilizer or organic manure.')
    if p_level != 'optimal':
        advice.append(f'Phosphorus is {p_level}; consider adding P-based fertilizer.')
    if k_level != 'optimal':
        advice.append(f'Potassium is {k_level}; adjust K fertilizer if necessary.')
    if not advice:
        advice.append('Soil nutrients and pH appear balanced for this crop. Continue standard management.')
    payload = {
        'cropType': crop_type,
        'ph': ph,
        'moisture': moisture,
        'nitrogen': nitrogen,
        'phosphorus': phosphorus,
        'potassium': potassium,
        'phLevel': ph_level,
        'moistureLevel': moisture_level,
        'nLevel': n_level,
        'pLevel': p_level,
        'kLevel': k_level,
        'recommendation': ' '.join(advice)
    }
    log_request(session.get('user_id'), 'soil', data, payload)
    return jsonify(payload)


@app.route('/api/weather', methods=['POST'])
def api_weather():
    data = request.get_json() or {}
    city = (data.get('city') or '').strip()
    crop = (data.get('crop') or '').strip().lower()
    if not city or not crop:
        return jsonify({'message': 'City and crop are required.'}), 400
    try:
        weather = fetch_weather_data(city)
    except RuntimeError as exc:
        return jsonify({'message': str(exc)}), 500
    advice = get_weather_advice(crop, weather['temp'], weather['humidity'], weather['condition'])
    humidity_risk = 'Low disease risk' if weather['humidity'] < 40 else 'High disease risk' if weather['humidity'] > 80 else 'Moderate moisture conditions.'
    payload = {
        'city': city,
        'crop': crop,
        'weather': weather,
        'advice': advice,
        'humidityRisk': humidity_risk
    }
    log_request(session.get('user_id'), 'weather', data, payload)
    return jsonify(payload)


@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json() or {}
    text = (data.get('text') or '').strip()
    language = (data.get('language') or 'english').strip().lower()
    if not text:
        return jsonify({'message': 'Message text is required.'}), 400
    if language not in RESPONSES:
        language = 'english'
    answer = get_chat_response(text, language)
    payload = {'text': answer, 'language': language}
    log_request(session.get('user_id'), 'chat', data, payload)
    return jsonify(payload)


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
