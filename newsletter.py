"""Monthly newsletter sender — sends in batches of 5 to all subscribers"""

import os
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pymongo import MongoClient

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://127.0.0.1:27017/apex-logic')
SMTP_HOST = os.getenv('SMTP_HOST', '')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USER = os.getenv('SMTP_USER', '')
SMTP_PASS = os.getenv('SMTP_PASS', '')
SMTP_FROM = os.getenv('SMTP_FROM', 'newsletter@apex-logic.net')
SITE_URL = os.getenv('SITE_URL', 'https://www.apex-logic.net')
BATCH_SIZE = 5
BATCH_DELAY = 10  # seconds between batches

def get_db():
    client = MongoClient(MONGO_URI)
    return client.get_default_database() if '/' in MONGO_URI.split('://')[-1] else client['apex-logic']

def get_recent_articles(db, limit=5):
    """Get most recent published articles for newsletter"""
    articles = list(db['news'].find(
        {'status': 'published'},
        {'title': 1, 'slug': 1, 'excerpt': 1, 'category': 1, 'publishedAt': 1}
    ).sort('publishedAt', -1).limit(limit))
    return articles

def get_active_subscribers(db):
    """Get all active newsletter subscribers"""
    return list(db['subscriptions'].find({'isActive': True}, {'email': 1}))

def build_newsletter_html(articles):
    """Build beautiful HTML newsletter"""
    article_html = ''
    for art in articles:
        url = f"{SITE_URL}/news/{art.get('slug', '')}"
        article_html += f'''
        <tr>
            <td style="padding: 20px 0; border-bottom: 1px solid #E2E8F0;">
                <span style="display:inline-block;padding:2px 8px;background:#EDE9FE;color:#6C63FF;border-radius:4px;font-size:11px;font-weight:600;margin-bottom:8px;">{art.get('category', 'Tech')}</span>
                <h3 style="margin:8px 0 4px;font-size:18px;"><a href="{url}" style="color:#0F172A;text-decoration:none;">{art.get('title', 'Untitled')}</a></h3>
                <p style="color:#64748B;font-size:14px;line-height:1.5;margin:0;">{art.get('excerpt', '')[:150]}...</p>
                <a href="{url}" style="color:#6C63FF;font-size:13px;font-weight:600;text-decoration:none;display:inline-block;margin-top:8px;">Read more →</a>
            </td>
        </tr>'''

    return f'''<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head>
<body style="margin:0;padding:0;background:#F8FAFC;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
<div style="max-width:600px;margin:0 auto;padding:40px 20px;">
    <div style="background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,0.1);">
        <!-- Header -->
        <div style="background:linear-gradient(135deg,#0B0F19,#131825);padding:32px;text-align:center;">
            <h1 style="margin:0;font-size:28px;font-weight:800;color:#F1F5F9;">Apex<span style="color:#6C63FF;">Logic</span></h1>
            <p style="margin:8px 0 0;color:#94A3B8;font-size:14px;">Monthly Newsletter — {datetime.now().strftime('%B %Y')}</p>
        </div>
        <!-- Content -->
        <div style="padding:32px;">
            <h2 style="font-size:22px;color:#0F172A;margin:0 0 8px;">Latest from the Blog</h2>
            <p style="color:#64748B;font-size:14px;margin:0 0 20px;">Here's what we've been writing about this month.</p>
            <table width="100%" cellpadding="0" cellspacing="0" border="0">
                {article_html}
            </table>
            <!-- CTA -->
            <div style="text-align:center;margin:32px 0 16px;">
                <a href="{SITE_URL}/news" style="display:inline-block;padding:14px 28px;background:linear-gradient(135deg,#6C63FF,#00D9FF);color:#fff;text-decoration:none;border-radius:8px;font-weight:700;font-size:14px;">View All Articles</a>
            </div>
            <!-- Services reminder -->
            <div style="background:#F8FAFC;border-radius:12px;padding:20px;margin-top:24px;text-align:center;">
                <p style="color:#0F172A;font-weight:600;margin:0 0 4px;">Need a web app, AI solution, or automation?</p>
                <p style="color:#64748B;font-size:13px;margin:0 0 12px;">Book a free consultation — we'd love to help.</p>
                <a href="{SITE_URL}/book" style="color:#6C63FF;font-weight:600;font-size:13px;text-decoration:none;">Book Now →</a>
            </div>
        </div>
        <!-- Footer -->
        <div style="padding:20px 32px;background:#F8FAFC;text-align:center;border-top:1px solid #E2E8F0;">
            <p style="color:#94A3B8;font-size:11px;margin:0;">© {datetime.now().year} Apex Logic · Multan 60000, Pakistan</p>
            <p style="color:#94A3B8;font-size:11px;margin:4px 0 0;">
                <a href="{SITE_URL}" style="color:#6C63FF;text-decoration:none;">Visit Website</a> ·
                <a href="{SITE_URL}/privacy" style="color:#94A3B8;text-decoration:none;">Unsubscribe</a>
            </p>
        </div>
    </div>
</div>
</body>
</html>'''

def send_email(to_email, subject, html_body):
    """Send a single email"""
    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = SMTP_FROM
    msg['To'] = to_email
    msg.attach(MIMEText(html_body, 'html'))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_FROM, to_email, msg.as_string())

def send_newsletter():
    """Send monthly newsletter in batches of 5"""
    if not SMTP_HOST:
        print("[Newsletter] SMTP not configured. Skipping.")
        return

    db = get_db()
    articles = get_recent_articles(db)

    if not articles:
        print("[Newsletter] No articles to send. Skipping.")
        return

    subscribers = get_active_subscribers(db)
    if not subscribers:
        print("[Newsletter] No active subscribers. Skipping.")
        return

    html = build_newsletter_html(articles)
    subject = f"Apex Logic Newsletter — {datetime.now().strftime('%B %Y')}"

    total = len(subscribers)
    sent = 0
    failed = 0

    print(f"[Newsletter] Sending to {total} subscribers in batches of {BATCH_SIZE}...")

    for i in range(0, total, BATCH_SIZE):
        batch = subscribers[i:i + BATCH_SIZE]
        for sub in batch:
            try:
                send_email(sub['email'], subject, html)
                sent += 1
                print(f"  ✓ Sent to {sub['email']} ({sent}/{total})")
            except Exception as e:
                failed += 1
                print(f"  ✗ Failed for {sub['email']}: {e}")

        # Delay between batches
        if i + BATCH_SIZE < total:
            print(f"  ⏳ Batch complete. Waiting {BATCH_DELAY}s before next batch...")
            time.sleep(BATCH_DELAY)

    # Log to DB
    db['newsletter_logs'].insert_one({
        'sent_at': datetime.utcnow(),
        'total_subscribers': total,
        'sent': sent,
        'failed': failed,
        'article_count': len(articles),
    })

    print(f"\n[Newsletter] Complete! Sent: {sent}, Failed: {failed}")

if __name__ == '__main__':
    send_newsletter()
