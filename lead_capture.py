"""Lead capture, qualification, and deal closing flow"""

import re
from datetime import datetime

# Conversation states
STATES = {
    'idle': 0,
    'greeting': 1,
    'qualifying': 2,
    'collecting_name': 3,
    'collecting_email': 4,
    'collecting_need': 5,
    'collecting_budget': 6,
    'collecting_timeline': 7,
    'presenting_solution': 8,
    'closing': 9,
    'completed': 10
}

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email.strip()))

class LeadManager:
    def __init__(self, db=None):
        self.db = db
        self.sessions = {}

    def get_session(self, session_id):
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                'state': STATES['idle'],
                'data': {},
                'history': [],
                'created_at': datetime.utcnow().isoformat()
            }
        return self.sessions[session_id]

    def detect_lead_intent(self, message):
        """Detect if user wants to start a project / is a potential lead"""
        lead_signals = [
            r'\b(need|want|looking for|interested in|build|create|develop|make)\b.*\b(website|app|system|platform|solution|chatbot|automation)\b',
            r'\b(hire|outsource|agency|freelance|partner)\b',
            r'\b(my (company|business|startup|project))\b',
            r'\b(can you (help|build|create|develop|make))\b',
            r'\b(project|proposal|scope|requirement)\b',
            r'\b(budget|invest|spend)\b.*\b(web|app|ai|software)\b',
        ]
        lower = message.lower()
        return any(re.search(p, lower) for p in lead_signals)

    def process(self, session_id, message):
        """Process message and return response + updated state"""
        session = self.get_session(session_id)
        state = session['state']
        lower = message.lower().strip()

        session['history'].append({'role': 'user', 'text': message, 'at': datetime.utcnow().isoformat()})

        # State machine
        if state == STATES['idle']:
            if self.detect_lead_intent(message):
                session['state'] = STATES['collecting_name']
                return self._respond(session, "That sounds exciting! I'd love to help scope this out. Let me collect a few details so we can give you the best recommendation.\n\n**What's your name?**")
            return None  # Let knowledge base handle it

        elif state == STATES['collecting_name']:
            name = message.strip().title()
            if len(name) < 2:
                return self._respond(session, "Could you share your name? It helps me personalize our conversation.")
            session['data']['name'] = name
            session['state'] = STATES['collecting_email']
            return self._respond(session, f"Nice to meet you, {name}! 😊\n\n**What's the best email to reach you at?**")

        elif state == STATES['collecting_email']:
            email = message.strip()
            if not validate_email(email):
                return self._respond(session, "That doesn't look like a valid email. Could you double-check? (e.g., you@company.com)")
            session['data']['email'] = email
            session['state'] = STATES['collecting_need']
            return self._respond(session, f"Got it! ✉️\n\n**Tell me about your project — what do you need built?** (e.g., 'a web app for managing inventory' or 'an AI chatbot for customer support')")

        elif state == STATES['collecting_need']:
            session['data']['need'] = message
            session['state'] = STATES['collecting_budget']

            # Classify the project type
            project_type = self._classify_project(message)
            session['data']['project_type'] = project_type

            return self._respond(session, f"Interesting project! Sounds like a **{project_type}** solution.\n\n**What's your approximate budget range?**\n\n• Under $5,000\n• $5,000 - $15,000\n• $15,000 - $30,000\n• $30,000 - $50,000\n• $50,000+\n• Not sure yet")

        elif state == STATES['collecting_budget']:
            session['data']['budget'] = message
            session['state'] = STATES['collecting_timeline']
            return self._respond(session, "**When are you looking to get started?**\n\n• ASAP\n• Within 1 month\n• 1-3 months\n• 3-6 months\n• Just exploring")

        elif state == STATES['collecting_timeline']:
            session['data']['timeline'] = message
            session['state'] = STATES['presenting_solution']
            return self._present_solution(session)

        elif state == STATES['presenting_solution']:
            if any(w in lower for w in ['yes', 'sure', 'okay', 'ok', 'sounds good', 'let', 'go ahead', 'proceed', 'book', 'schedule']):
                session['state'] = STATES['closing']
                return self._close_deal(session)
            elif any(w in lower for w in ['no', 'not', 'maybe', 'think', 'later', 'wait']):
                session['state'] = STATES['completed']
                self._save_lead(session, 'warm')
                return self._respond(session, f"No problem, {session['data'].get('name', 'friend')}! Take your time. Here's what you can do when you're ready:\n\n📊 Get a detailed estimate: apex-logic.net/estimate\n📞 Book a free call: apex-logic.net/book\n📧 Email us: contact@apex-logic.net\n\nWe'll also send you a summary to {session['data'].get('email', 'your email')}. Thanks for chatting!")
            else:
                return self._respond(session, "I understand you might have more questions. Feel free to ask anything! Or would you like to:\n\n1. **Book a free consultation** to discuss in detail\n2. **Get a detailed estimate** for your project\n3. **Ask more questions** about our process")

        elif state == STATES['closing']:
            session['state'] = STATES['completed']
            self._save_lead(session, 'hot')
            return self._respond(session, f"🎉 Fantastic! Here's what happens next:\n\n1. We'll send a confirmation to **{session['data'].get('email')}**\n2. Our team reviews your project details (within 24 hours)\n3. We'll reach out to schedule a discovery call\n\n📞 Or book immediately: apex-logic.net/book\n\nThanks for choosing Apex Logic, {session['data'].get('name', '')}! We're excited to work with you. 🚀")

        return None

    def _classify_project(self, description):
        lower = description.lower()
        if any(w in lower for w in ['saas', 'platform', 'subscription', 'multi-tenant']):
            return 'SaaS Platform'
        if any(w in lower for w in ['ai', 'chatbot', 'machine learning', 'ml', 'automation']):
            return 'AI & Automation'
        if any(w in lower for w in ['ecommerce', 'e-commerce', 'shop', 'store', 'cart']):
            return 'E-Commerce'
        if any(w in lower for w in ['mobile', 'ios', 'android', 'app']):
            return 'Mobile/Web App'
        if any(w in lower for w in ['dashboard', 'analytics', 'data', 'report']):
            return 'Data & Analytics'
        if any(w in lower for w in ['website', 'landing', 'portfolio', 'blog']):
            return 'Website'
        return 'Web Application'

    def _present_solution(self, session):
        data = session['data']
        name = data.get('name', 'there')
        project_type = data.get('project_type', 'Web Application')

        # Estimate based on project type and budget
        estimates = {
            'Website': ('2-4 weeks', '$2,500 - $8,000'),
            'Web Application': ('6-12 weeks', '$8,000 - $25,000'),
            'SaaS Platform': ('3-6 months', '$20,000 - $60,000'),
            'AI & Automation': ('4-10 weeks', '$5,000 - $30,000'),
            'E-Commerce': ('4-8 weeks', '$10,000 - $35,000'),
            'Mobile/Web App': ('8-16 weeks', '$12,000 - $40,000'),
            'Data & Analytics': ('3-8 weeks', '$5,000 - $20,000'),
        }
        timeline, price_range = estimates.get(project_type, ('6-12 weeks', '$8,000 - $25,000'))

        response = f"Great news, {name}! Here's what I recommend:\n\n"
        response += f"📋 **Project:** {project_type}\n"
        response += f"⏱️ **Estimated Timeline:** {timeline}\n"
        response += f"💰 **Investment Range:** {price_range}\n\n"
        response += "**What's included:**\n"
        response += "✅ Custom design & development\n"
        response += "✅ Responsive & mobile-optimized\n"
        response += "✅ SEO & performance optimization\n"
        response += "✅ 24-month free support\n"
        response += "✅ Source code ownership\n\n"
        response += "**Ready to move forward?** I can:\n"
        response += "1. Set up a free consultation call\n"
        response += "2. Send you a detailed proposal\n\n"
        response += "What do you say? 🚀"

        return self._respond(session, response)

    def _close_deal(self, session):
        data = session['data']
        self._save_lead(session, 'hot')
        return None  # Handled in the state machine above

    def _save_lead(self, session, temperature='warm'):
        """Save lead to database"""
        if self.db:
            try:
                lead_data = {
                    **session['data'],
                    'temperature': temperature,
                    'conversation_history': session['history'],
                    'created_at': datetime.utcnow(),
                }
                self.db['chatbot_leads'].insert_one(lead_data)
            except Exception as e:
                print(f"[Lead Save Error]: {e}")

    def _respond(self, session, text):
        session['history'].append({'role': 'bot', 'text': text, 'at': datetime.utcnow().isoformat()})
        return text

lead_manager = LeadManager()
