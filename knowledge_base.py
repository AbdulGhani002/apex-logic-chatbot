"""Apex Logic Knowledge Base — pattern matching + TF-IDF retrieval"""

import re
import math
from collections import Counter

# Company knowledge organized by topic
KNOWLEDGE = {
    "services": {
        "web_development": {
            "keywords": ["web", "website", "frontend", "backend", "fullstack", "react", "next", "nextjs", "node", "app", "application", "webapp"],
            "response": "We build high-performance web applications using Next.js, React, TypeScript, and Node.js. Our web development services include:\n\n• Custom web applications (from $2,500)\n• E-commerce platforms (from $10,000)\n• SaaS products (from $20,000)\n• Landing pages & marketing sites\n• API development & integration\n\nAll projects include responsive design, SEO optimization, and 24-month support.",
            "follow_up": "Would you like to discuss your web project? I can help scope it out right now."
        },
        "ai_automation": {
            "keywords": ["ai", "artificial", "intelligence", "machine", "learning", "chatbot", "automation", "automate", "bot", "ml", "nlp", "gpt", "llm"],
            "response": "We develop custom AI & automation solutions:\n\n• AI chatbots & virtual assistants (from $1,500)\n• Machine learning models & predictions\n• Workflow automation (from $1,000)\n• Data processing pipelines\n• LLM integration & fine-tuning\n\nWe work with Python, TensorFlow, and modern ML frameworks.",
            "follow_up": "What kind of AI solution are you looking for?"
        },
        "data_engineering": {
            "keywords": ["data", "analytics", "dashboard", "database", "pipeline", "etl", "reporting", "visualization"],
            "response": "Our data engineering services help you make data-driven decisions:\n\n• Real-time analytics dashboards\n• Data pipeline design (ETL/ELT)\n• Database architecture & optimization\n• Business intelligence solutions\n• Custom reporting tools\n\nWe work with MongoDB, PostgreSQL, Redis, and modern data tools.",
            "follow_up": "Tell me about your data needs — what are you trying to measure or analyze?"
        },
        "saas": {
            "keywords": ["saas", "software", "service", "platform", "product", "subscription", "multi-tenant", "startup"],
            "response": "End-to-end SaaS product development:\n\n• Multi-tenant architecture design\n• Stripe/payment integration\n• User management & auth\n• Admin dashboards\n• Growth-ready infrastructure\n• API-first approach\n\nFrom concept to launch, starting at $20,000.",
            "follow_up": "Do you have a SaaS idea in mind? I'd love to hear about it!"
        }
    },
    "pricing": {
        "general": {
            "keywords": ["price", "pricing", "cost", "how much", "budget", "rate", "charge", "fee", "expensive", "affordable", "cheap", "quote", "estimate"],
            "response": "Our pricing is project-based and depends on scope:\n\n💰 **Starter** (from $2,500): Websites, landing pages, basic apps\n💎 **Professional** (from $8,000): Web apps, custom features, integrations\n🏢 **Enterprise** (from $20,000): Full platforms, SaaS, AI solutions\n\nWe also offer:\n• Monthly retainers starting at $1,000/mo\n• Hourly consulting at $75-150/hr\n\nGet an instant estimate at apex-logic.net/estimate",
            "follow_up": "What's your approximate budget range? This helps me recommend the right solution."
        }
    },
    "process": {
        "how_we_work": {
            "keywords": ["process", "how", "work", "methodology", "approach", "timeline", "long", "fast", "steps", "workflow"],
            "response": "Our proven 4-step process:\n\n1️⃣ **Discovery** (1-2 weeks): We understand your goals, requirements, and users\n2️⃣ **Design** (1-2 weeks): Wireframes, prototypes, and visual design\n3️⃣ **Development** (2-12 weeks): Agile sprints with weekly demos\n4️⃣ **Launch & Support** (ongoing): Deployment, monitoring, 24-month support\n\nTypical project timelines:\n• Simple website: 2-4 weeks\n• Web application: 6-12 weeks\n• SaaS platform: 3-6 months",
            "follow_up": "When are you looking to get started?"
        }
    },
    "company": {
        "about": {
            "keywords": ["about", "who", "team", "company", "founded", "history", "location", "based", "where"],
            "response": "Apex Logic is a software development company based in Multan, Pakistan. We're a remote-first team of engineers, designers, and AI specialists.\n\n• 50+ projects delivered\n• 50+ happy clients worldwide\n• 170+ articles published\n• 99.9% uptime guarantee\n• 24-month support included\n\nOur team includes full-stack engineers, AI/ML specialists, UI/UX designers, and project managers.",
            "follow_up": "Would you like to meet the team? Visit apex-logic.net/team"
        },
        "support": {
            "keywords": ["support", "help", "issue", "bug", "fix", "maintain", "maintenance"],
            "response": "Every project includes 24 months of free support:\n\n• Bug fixes & security patches\n• Performance monitoring\n• Minor feature adjustments\n• Priority email support (< 24hr response)\n• Monthly health reports\n\nFor existing clients, email support@apex-logic.net or use the Client Portal at apex-logic.net/portal",
            "follow_up": "Are you an existing client needing support?"
        }
    },
    "contact": {
        "reach_us": {
            "keywords": ["contact", "email", "phone", "reach", "call", "message", "talk"],
            "response": "Get in touch with us:\n\n📧 Email: contact@apex-logic.net\n📞 Phone: +92 308 8362012\n📍 Location: Multan 60000, Pakistan\n\nOr use our contact form at apex-logic.net/contact\n\nBusiness hours: Mon-Fri 9AM-6PM, Sat 10AM-2PM (PKT)",
            "follow_up": "I can also collect your details right now if you'd like us to reach out!"
        },
        "booking": {
            "keywords": ["book", "schedule", "meeting", "consultation", "appointment", "demo", "call"],
            "response": "Book a free 30-minute consultation:\n\n🗓️ Visit apex-logic.net/book\n• Choose your service area\n• Pick a date & time\n• Get confirmation within hours\n\nSlots available Mon-Fri 9AM-5PM.",
            "follow_up": "Want me to help you decide which service to book for?"
        }
    }
}

# Greeting patterns
GREETINGS = {
    "patterns": [r"\b(hi|hello|hey|howdy|greetings|good\s*(morning|afternoon|evening))\b"],
    "responses": [
        "Hello! 👋 Welcome to Apex Logic! I'm here to help you with:\n\n• Learning about our services\n• Getting project estimates\n• Scoping your project idea\n• Booking a consultation\n\nWhat brings you here today?",
        "Hi there! Great to have you. I can help with web development, AI solutions, or answer any questions about Apex Logic. What are you interested in?",
        "Hey! Welcome! Whether you need a website, web app, AI solution, or automation — I'm here to help. What can I do for you?"
    ]
}

FAREWELLS = {
    "patterns": [r"\b(bye|goodbye|see you|later|thanks|thank|cheers)\b"],
    "responses": [
        "Thanks for chatting! Don't hesitate to come back anytime. You can also:\n• Book a call: apex-logic.net/book\n• Get an estimate: apex-logic.net/estimate\n• Contact us: contact@apex-logic.net\n\nHave a great day! 🚀",
        "Goodbye! If you need anything, we're always here. Visit apex-logic.net or email contact@apex-logic.net. Take care! 👋"
    ]
}

class KnowledgeBase:
    def __init__(self):
        self.entries = []
        self._build_index()

    def _build_index(self):
        """Flatten knowledge into searchable entries"""
        for category, topics in KNOWLEDGE.items():
            for topic_key, topic in topics.items():
                self.entries.append({
                    "category": category,
                    "topic": topic_key,
                    "keywords": topic["keywords"],
                    "response": topic["response"],
                    "follow_up": topic.get("follow_up", ""),
                })

    def _tokenize(self, text):
        """Simple tokenizer"""
        return re.findall(r'\b[a-z]+\b', text.lower())

    def _score_match(self, query_tokens, keywords):
        """Score how well query matches keywords"""
        score = 0
        query_text = ' '.join(query_tokens)
        for kw in keywords:
            kw_lower = kw.lower()
            if kw_lower in query_text:
                score += 3  # exact substring match
            for token in query_tokens:
                if token == kw_lower:
                    score += 5  # exact word match
                elif kw_lower.startswith(token) or token.startswith(kw_lower):
                    score += 2  # partial match
        return score

    def find_best_match(self, query):
        """Find the best matching knowledge entry"""
        tokens = self._tokenize(query)
        if not tokens:
            return None

        best_score = 0
        best_entry = None

        for entry in self.entries:
            score = self._score_match(tokens, entry["keywords"])
            if score > best_score:
                best_score = score
                best_entry = entry

        if best_score >= 3:  # minimum threshold
            return best_entry
        return None

kb = KnowledgeBase()
