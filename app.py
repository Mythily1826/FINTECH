from flask import Flask, render_template, request, redirect, Response
from datetime import datetime
import json
import csv
import os


app = Flask(__name__)

DATA_FILE = "budget_records.json"

# In-memory data for current session
budget_data = {
    "budget": 0,
    "needs_budget": 0,
    "wants_budget": 0,
    "savings_budget": 0,
    "expenses": [],
    "datetime": None
}

# Investment tip logic
def get_investment_tips(savings_amount):
    tips = []
    if savings_amount >= 1000:
        tips.append("💼 Start a SIP (Systematic Investment Plan)")
    if savings_amount >= 5000:
        tips.append("📈 Consider ELSS for tax-saving")
    if savings_amount >= 10000:
        tips.append("🏠 Start saving for long-term goals (Retirement, Home)")
    if savings_amount >= 20000:
        tips.append("💰 Look into Fixed Deposits or Mutual Funds")
    if not tips:
        tips.append("📊 Try saving more to start investing.")
    return tips

# Home page - Set budget
@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        try:
            budget = float(request.form['budget'])
            budget_data['budget'] = budget
            budget_data['needs_budget'] = budget * 0.5
            budget_data['wants_budget'] = budget * 0.3
            budget_data['savings_budget'] = budget * 0.2
            budget_data['expenses'] = []
            budget_data['datetime'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return redirect('/track')
        except ValueError:
            return "Invalid budget value."
    return render_template('form.html')


# Expense tracking
@app.route('/track', methods=['GET', 'POST'])
def track():
    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            category = request.form['category']
            note = request.form['note']
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            budget_data['expenses'].append({
                'amount': amount,
                'category': category,
                'note': note,
                'timestamp': timestamp
            })
        except ValueError:
            return "Invalid input"

    needs_spent = sum(e['amount'] for e in budget_data['expenses'] if e['category'] == 'Need')
    wants_spent = sum(e['amount'] for e in budget_data['expenses'] if e['category'] == 'Want')
    
    # Remaining within categories
    needs_remaining = budget_data['needs_budget'] - needs_spent
    wants_remaining = budget_data['wants_budget'] - wants_spent

    # Adjust from savings if overspent
    overspent = 0
    if needs_remaining < 0:
        overspent += abs(needs_remaining)
    if wants_remaining < 0:
        overspent += abs(wants_remaining)

    actual_savings = budget_data['savings_budget'] - overspent

    invest_tips = get_investment_tips(actual_savings)

    return render_template(
        'track.html',
        data=budget_data,
        needs_spent=needs_spent,
        wants_spent=wants_spent,
        needs_remaining=needs_remaining,
        wants_remaining=wants_remaining,
        actual_savings=actual_savings,
        invest_tips=invest_tips
    )

# Save to history and view
@app.route('/history')
def show_history():
    try:
        with open(DATA_FILE, 'r') as f:
            records = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        records = []

    return render_template('history.html', records=records)


# Export data as CSV
@app.route('/export')
def export_csv():
    try:
        with open(DATA_FILE, 'r') as f:
            records = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        records = []

    def generate():
        yield 'Date,Budget,Total Spent,Category,Amount,Note,Timestamp\n'
        for record in records:
            for exp in record['expenses']:
                yield f"{record['datetime']},{record['budget']},{record['total_spent']},{exp['category']},{exp['amount']},{exp['note']},{exp['timestamp']}\n"

    return Response(generate(), mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment; filename=budget_history.csv'})


# Save budget & expenses to file when app stops
@app.route('/save')
def save_data():
    try:
        with open(DATA_FILE, 'r') as f:
            records = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        records = []

    total_spent = sum(e['amount'] for e in budget_data['expenses'])

    records.append({
        'datetime': budget_data['datetime'],
        'budget': budget_data['budget'],
        'total_spent': total_spent,
        'expenses': budget_data['expenses']
    })

    with open(DATA_FILE, 'w') as f:
        json.dump(records, f, indent=4)

    return redirect('/history')

@app.route('/aibot', methods=['GET', 'POST'])
def aibot():
    bot_reply = ""
    if request.method == 'POST':
        user_message = request.form['message'].lower()

        # --- Stock-specific responses ---
        stock_data = {
            "reliance": "📊 Reliance Industries is a diversified conglomerate with strong presence in energy, retail, and telecom (Jio). Current price: ₹{{RELIANCE_PRICE}}",
            "tcs": "💻 TCS is India's leading IT services company known for global reach and consistent performance. Current price: ₹{{TCS_PRICE}}",
            "infosys": "💼 Infosys is a global tech giant with strong digital transformation services. Current price: ₹{{INFOSYS_PRICE}}",
            "hdfc bank": "🏦 HDFC Bank is one of India’s top private banks, known for strong fundamentals. Current price: ₹{{HDFC_BANK_PRICE}}",
            "icici bank": "🏛️ ICICI Bank is a major player in retail and corporate banking in India. Current price: ₹{{ICICI_BANK_PRICE}}",
            "axis bank": "🏢 Axis Bank is growing fast in digital banking and credit services. Current price: ₹{{AXIS_BANK_PRICE}}",
            "sbi": "🪙 SBI is India’s largest public sector bank, offering wide reach and stable growth. Current price: ₹{{SBI_PRICE}}",
            "lt": "🔧 Larsen & Toubro is a major engineering and infrastructure company. Current price: ₹{{LT_PRICE}}",
            "asian paints": "🎨 Asian Paints is a leader in decorative paints and home improvement. Current price: ₹{{ASIAN_PAINTS_PRICE}}",
            "hcl": "💻 HCL Tech offers global IT and software services, especially in cloud and cybersecurity. Current price: ₹{{HCL_PRICE}}",
            "wipro": "🌐 Wipro is known for IT consulting and global outsourcing. Current price: ₹{{WIPRO_PRICE}}",
            "bharti airtel": "📡 Airtel is India’s top telecom player with growing digital services. Current price: ₹{{AIRTEL_PRICE}}",
            "coal india": "⛏️ Coal India is the world’s largest coal producer, vital for energy needs. Current price: ₹{{COAL_INDIA_PRICE}}",
            "ongc": "🛢️ ONGC is a government-backed oil and gas exploration company. Current price: ₹{{ONGC_PRICE}}",
            "tata motors": "🚗 Tata Motors manufactures passenger and commercial vehicles. Current price: ₹{{TATA_MOTORS_PRICE}}",
            "maruti": "🚘 Maruti Suzuki dominates India’s car market. Current price: ₹{{MARUTI_PRICE}}",
            "adani enterprises": "🏗️ Adani Enterprises operates across infra, energy, and logistics. Current price: ₹{{ADANI_ENT_PRICE}}",
            "adani power": "⚡ Adani Power is a major thermal power producer. Current price: ₹{{ADANI_POWER_PRICE}}",
            "hindustan unilever": "🧼 HUL leads in FMCG space with brands like Surf, Dove, etc. Current price: ₹{{HUL_PRICE}}",
            "itc": "🍀 ITC spans FMCG, hotels, paper, and tobacco. Great dividend history. Current price: ₹{{ITC_PRICE}}"
        }

        for stock in stock_data:
            if stock in user_message:
                bot_reply = stock_data[stock].replace("{{", "").replace("}}", "")
                break

        # --- Educational prompts ---
        if not bot_reply:
            if "what is stock" in user_message:
                bot_reply = "📈 A stock is a type of investment that represents ownership in a company. When you own a stock, you own a piece of that company."
            elif "what is trading" in user_message:
                bot_reply = "💹 Trading is the act of buying and selling financial assets like stocks or crypto to make a profit. It can be done short-term or long-term."
            elif "budgeting basics" in user_message:
                bot_reply = "📊 Budgeting is planning how to spend your money wisely. It involves setting limits on expenses and prioritizing needs over wants."
            elif "saving strategies" in user_message:
                bot_reply = "💰 Save a portion of your income first (pay yourself first), avoid impulse spending, use auto-savings tools, and cut down on non-essentials."
            elif "investing 101" in user_message:
                bot_reply = "🧠 Investing means putting your money to work in assets like stocks, bonds, or real estate to grow it over time. Diversification is key!"
            elif "credit and debt" in user_message:
                bot_reply = "💳 Credit lets you borrow money with the promise to repay later. Debt is what you owe. Managing them well keeps your finances healthy."

            # --- General financial advice prompts ---
            elif "emergency savings" in user_message:
                bot_reply = "🛡️ Always keep an emergency fund that covers 3-6 months of your living expenses. This will help you manage unexpected situations like medical bills or job loss."
            elif "how to save money" in user_message:
                bot_reply = "💡 Start by cutting back on discretionary expenses, automating your savings, and tracking your spending habits. Every little bit helps!"
            elif "retirement planning" in user_message:
                bot_reply = "🧓 Start planning early! Contribute regularly to PPF, NPS, or retirement-focused mutual funds. The earlier you start, the more you benefit from compounding."
            elif "best savings account" in user_message:
                bot_reply = "🏦 Look for accounts with high interest rates and no monthly fees. Some online banks offer better rates than traditional banks."
            elif "emergency fund" in user_message:
                bot_reply = "🛡️ Build an emergency fund that can cover 3–6 months of your expenses. Keep it in a liquid fund or a high-interest savings account."
            elif "how to invest" in user_message:
                bot_reply = "📈 Start with low-cost index funds, blue-chip stocks, or mutual funds. These are stable and generally perform well over the long term."
            elif "compound interest" in user_message:
                bot_reply = "🧠 Compounding means earning interest on your interest. The earlier you start saving or investing, the more your money grows over time."
            elif "loan advice" in user_message:
                bot_reply = "💡 Avoid loans with high-interest rates. Try to repay high-interest loans first and consider consolidating your debts to save on interest."
            elif "credit score" in user_message:
                bot_reply = "💳 Your credit score affects your ability to borrow. Maintain a good score by paying your bills on time and keeping credit usage low."
            elif "investment strategies" in user_message:
                bot_reply = "💼 Diversify your investments across different assets (stocks, bonds, real estate) and time frames (short, medium, and long-term) for balanced growth."

            # --- Specific investment types ---
            elif "mutual fund" in user_message:
                bot_reply = "📘 Try Axis Bluechip (large-cap stability) or SBI Small Cap (high growth). Mutual funds diversify your risk while allowing professional management."
            elif "savings account" in user_message:
                bot_reply = "🏦 Banks like IDFC First or Kotak 811 offer better interest and zero-balance accounts. Ideal for liquidity and short-term needs."
            elif "emergency fund" in user_message:
                bot_reply = "🛡️ Build a fund covering 3–6 months of expenses. Keep it in a liquid fund or high-interest savings account. This protects you from unexpected job loss or emergencies."
            elif "gold" in user_message:
                bot_reply = "✨ Digital gold, SGBs, or ETFs are better than physical gold. They offer safety, convenience, and in SGBs, you even earn interest!"
            elif "crypto" in user_message:
                bot_reply = "⚠️ Crypto is highly volatile. If you're investing, limit it to <5% of your portfolio. Stick to BTC and ETH. Never invest what you can't afford to lose."
            elif "debt fund" in user_message:
                bot_reply = "📉 Debt funds are lower-risk and ideal for short-term goals. Try liquid or short-duration funds. They're more stable than equity but offer better returns than FDs."
            elif "nifty" in user_message or "index fund" in user_message:
                bot_reply = "📈 Nifty 50 or Sensex funds mirror the top companies of India. They're low-cost, diversified, and perfect for long-term, passive investors."
            elif "sip" in user_message:
                bot_reply = "📆 SIPs help you invest regularly, smooth out market volatility, and build discipline. They're ideal for building wealth slowly and steadily."
            elif "retirement" in user_message:
                bot_reply = "🧓 Start early with PPF, NPS, or retirement-focused mutual funds. Compound interest works best with time—small investments now can grow big later."
            elif "tax saving" in user_message:
                bot_reply = "🧾 Use Section 80C options like ELSS (also gives returns), PPF (safe), or NPS (retirement + tax). You save tax while building wealth."
            elif "ppf" in user_message:
                bot_reply = "🏛️ PPF gives ~7-8% tax-free interest, backed by the government. A great low-risk long-term option, especially for retirement."
            elif "nps" in user_message:
                bot_reply = "🔐 NPS is a market-linked pension scheme with tax benefits. Low charges, decent returns, and steady growth till retirement."
            elif "loan" in user_message:
                bot_reply = "📉 Avoid high-interest loans. Personal loans and credit card debt can hurt your finances. Always compare rates and repay on time."
            elif "credit card" in user_message:
                bot_reply = "💳 Use credit cards smartly—pay in full every month, avoid revolving credit, and use reward points efficiently. This boosts your credit score."
            elif "budget" in user_message:
                bot_reply = "📋 Use the 50/30/20 rule: 50% on needs, 30% on wants, and 20% on savings. It keeps spending in check and builds healthy money habits."
            elif "best investment" in user_message:
                bot_reply = "💼 There's no one-size-fits-all. But for most: index funds, blue-chip stocks, and SIPs offer a safe, consistent way to grow wealth over time."
            elif "compound interest" in user_message:
                bot_reply = "🧠 Compounding means your money earns money—then that earned money earns more. Start early, even with small amounts, to grow your wealth exponentially."
            elif "hi" in user_message or "hello" in user_message:
                bot_reply = "Hey! I’m your smart budget bot 🤖. Ask me anything about saving, investing, SIPs, budgeting, or even tax hacks!"
            else:
                bot_reply = (
                    "🤔 I’m still learning! Try questions like:\n"
                    "- 'How can I save more?'\n"
                    "- 'Best stocks for long term?'\n"
                    "- 'What’s a good mutual fund?'\n"
                    "- 'How to plan for retirement?'"
                )

    return render_template("aibot.html", reply=bot_reply)








if __name__ == '__main__':
    app.run(debug=True)
