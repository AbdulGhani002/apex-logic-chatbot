"""Apex Logic Chatbot Microservice — No external AI APIs"""

import os
import random
import re
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient

from knowledge_base import kb, GREETINGS, FAREWELLS
from lead_capture import lead_manager, LeadManager

app = Flask(__name__)
CORS(app, origins=['http://localhost:3000', 'https://www.apex-logic.net'])

# MongoDB
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://127.0.0.1:27017/apex-logic')
client = MongoClient(MONGO_URI)
db = client.get_default_database() if '/' in MONGO_URI.split('://')[-1] else client['apex-logic']

# Initialize lead manager with DB
lead_manager.db = db

def get_chatbot_response(message, session_id):
    """Main response logic — no external APIs"""
    lower = message.lower().strip()

    # 1. Check if lead capture flow is active
    lead_response = lead_manager.process(session_id, message)
    if lead_response:
        return lead_response

    # 2. Check greetings
    for pattern in GREETINGS['patterns']:
        if re.search(pattern, lower):
            return random.choice(GREETINGS['responses'])

    # 3. Check farewells
    for pattern in FAREWELLS['patterns']:
        if re.search(pattern, lower):
            return random.choice(FAREWELLS['responses'])

    # 4. Check if this is a lead intent (start capture)
    if lead_manager.detect_lead_intent(message):
        lead_response = lead_manager.process(session_id, message)
        if lead_response:
            return lead_response

    # 5. Search knowledge base
    match = kb.find_best_match(message)
    if match:
        response = match['response']
        if match.get('follow_up'):
            response += f"\n\n{match['follow_up']}"
        return response

    # 6. Default fallback
    return ("I'd be happy to help! Here's what I can assist with:\n\n"
            "• **Our services** — web dev, AI, automation, SaaS\n"
            "• **Pricing & estimates** — get instant project estimates\n"
            "• **Project scoping** — tell me about your idea\n"
            "• **Booking** a free consultation\n"
            "• **Company info** — our team, process, support\n\n"
            "Just ask anything, or say **'I need a project built'** to get started! 🚀")

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'service': 'apex-chatbot', 'timestamp': datetime.utcnow().isoformat()})

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    message = data.get('message', '').strip()
    session_id = data.get('sessionId', 'anonymous')

    if not message:
        return jsonify({'reply': 'Please type a message.'}), 400

    # Save user message
    try:
        db['chat_messages'].insert_one({
            'sessionId': session_id,
            'role': 'user',
            'text': message[:2000],
            'source': 'python-chatbot',
            'createdAt': datetime.utcnow(),
        })
    except Exception:
        pass

    # Generate response
    reply = get_chatbot_response(message, session_id)

    # Save bot response
    try:
        db['chat_messages'].insert_one({
            'sessionId': session_id,
            'role': 'bot',
            'text': reply,
            'source': 'python-chatbot',
            'createdAt': datetime.utcnow(),
        })
    except Exception:
        pass

    # Track analytics
    try:
        db['chatbot_analytics'].insert_one({
            'sessionId': session_id,
            'message_length': len(message),
            'matched_topic': None,
            'is_lead': lead_manager.get_session(session_id)['state'] > 0,
            'createdAt': datetime.utcnow(),
        })
    except Exception:
        pass

    return jsonify({'reply': reply})

@app.route('/leads', methods=['GET'])
def get_leads():
    """Admin endpoint to view captured leads"""
    # Simple auth check
    auth = request.headers.get('Authorization', '')
    if auth != f"Bearer {os.getenv('ADMIN_PASSWORD', 'admin')}":
        return jsonify({'error': 'Unauthorized'}), 401

    leads = list(db['chatbot_leads'].find({}, {'_id': 0}).sort('created_at', -1).limit(50))
    return jsonify({'leads': leads, 'count': len(leads)})

@app.route('/analytics', methods=['GET'])
def get_analytics():
    """Chatbot usage analytics"""
    auth = request.headers.get('Authorization', '')
    if auth != f"Bearer {os.getenv('ADMIN_PASSWORD', 'admin')}":
        return jsonify({'error': 'Unauthorized'}), 401

    total_messages = db['chat_messages'].count_documents({'source': 'python-chatbot'})
    total_leads = db['chatbot_leads'].count_documents({})
    hot_leads = db['chatbot_leads'].count_documents({'temperature': 'hot'})

    return jsonify({
        'total_messages': total_messages,
        'total_leads': total_leads,
        'hot_leads': hot_leads,
        'conversion_rate': f"{(hot_leads/max(total_leads,1))*100:.1f}%"
    })

if __name__ == '__main__':
    port = int(os.getenv('CHATBOT_PORT', '8009'))
    print(f"🤖 Apex Logic Chatbot running on port {port}")
    print(f"📚 Knowledge base loaded: {len(kb.entries)} topics")
    app.run(host='0.0.0.0', port=port, debug=os.getenv('NODE_ENV') != 'production')
