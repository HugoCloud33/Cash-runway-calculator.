from datetime import date
from flask import Flask, render_template_string, request

app = Flask(__name__)

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cash Runway Calculator</title>
<style>
  body { font-family: Arial, sans-serif; background:#f4f6f9; margin:0; padding:20px; }
  .card { max-width:560px; margin:30px auto; background:#fff; padding:28px;
          border-radius:12px; box-shadow:0 2px 10px rgba(0,0,0,.1); }
  h1 { margin-top:0; font-size:1.6rem; }
  label { display:block; margin-top:14px; font-weight:bold; font-size:.9rem; }
  input { width:100%; padding:10px; margin-top:5px; box-sizing:border-box;
          border:1px solid #ccc; border-radius:6px; font-size:1rem; }
  button { margin-top:20px; width:100%; padding:12px; background:#2563eb;
           color:#fff; border:0; border-radius:6px; font-size:1rem; cursor:pointer; }
  button:hover { background:#1d4ed8; }
  .result { margin-top:24px; padding:16px; border-radius:8px; }
  .good { background:#dcfce7; } .warn { background:#fef9c3; }
  .bad { background:#fee2e2; } .info { background:#dbeafe; }
  .error { color:#b91c1c; margin-top:12px; }
  table { width:100%; border-collapse:collapse; margin-top:10px; }
  td { padding:6px 0; border-bottom:1px solid rgba(0,0,0,.08); }
  td:last-child { text-align:right; font-weight:bold; }
</style>
</head>
<body>
<div class="card">
  <h1>Cash Runway Calculator</h1>
  <p>Find out how many months your business can operate before running out of cash.</p>
  <form method="POST">
    <label>Current cash balance ($)
      <input type="number" step="0.01" min="0" name="cash" value="{{ form.cash }}" required></label>
    <label>Monthly expenses ($)
      <input type="number" step="0.01" min="0" name="expenses" value="{{ form.expenses }}" required></label>
    <label>Monthly revenue ($)
      <input type="number" step="0.01" min="0" name="revenue" value="{{ form.revenue }}" required></label>
    <label>Monthly revenue growth (%) <small>(optional)</small>
      <input type="number" step="0.1" name="growth" value="{{ form.growth }}"></label>
    <button type="submit">Calculate</button>
  </form>

  {% if error %}<div class="error">{{ error }}</div>{% endif %}

  {% if result %}
  <div class="result {{ result.css }}">
    <h2 style="margin-top:0">{{ result.headline }}</h2>
    <p>{{ result.message }}</p>
    <table>
      <tr><td>Net monthly burn</td><td>${{ "{:,.2f}".format(result.burn) }}</td></tr>
      {% if result.months is not none %}
      <tr><td>Runway (months)</td><td>{{ "%.1f"|format(result.months) }}</td></tr>
      <tr><td>Estimated cash-out date</td><td>{{ result.out_date }}</td></tr>
      {% endif %}
    </table>
  </div>
  {% endif %}
</div>
</body>
</html>
"""


def add_months(start, months):
    """Return a date `months` whole months after start."""
    total = start.month - 1 + months
    year = start.year + total // 12
    month = total % 12 + 1
    return date(year, month, 1)


def calculate_runway(cash, expenses, revenue, growth_pct):
    """Return (months, burn). months is None if the business is not burning cash."""
    burn = expenses - revenue
    if growth_pct == 0:
        if burn <= 0:
            return None, burn
        return cash / burn, burn

    # With revenue growth, simulate month by month (cap at 10 years)
    g = growth_pct / 100
    balance = cash
    rev = revenue
    for month in range(1, 121):
        net = expenses - rev
        balance -= net
        if balance <= 0:
            # interpolate the fraction of the final month
            prev_balance = balance + net
            fraction = prev_balance / net if net > 0 else 0
            return (month - 1) + fraction, burn
        rev *= 1 + g
    return None, burn  # survives 10 years


@app.route("/", methods=["GET", "POST"])
def index():
    form = {"cash": "", "expenses": "", "revenue": "", "growth": "0"}
    result, error = None, None

    if request.method == "POST":
        form.update({k: request.form.get(k, "") for k in form})
        try:
            cash = float(form["cash"])
            expenses = float(form["expenses"])
            revenue = float(form["revenue"])
            growth = float(form["growth"] or 0)
            if min(cash, expenses, revenue) < 0:
                raise ValueError
        except ValueError:
            error = "Please enter valid, non-negative numbers."
        else:
            months, burn = calculate_runway(cash, expenses, revenue, growth)
            if months is None:
                result = {
                    "css": "info", "burn": burn, "months": None,
                    "headline": "Sustainable",
                    "message": "Your revenue covers expenses, or grows fast enough "
                               "that you won't run out of cash within 10 years.",
                }
            else:
                if months >= 18:
                    css, label = "good", "Healthy runway"
                elif months >= 6:
                    css, label = "warn", "Moderate runway"
                else:
                    css, label = "bad", "Critical runway"
                out = add_months(date.today(), int(months))
                result = {
                    "css": css, "burn": burn, "months": months,
                    "headline": f"{label}: {months:.1f} months",
                    "message": "Aim for 12-18+ months so you have time to raise "
                               "money or cut costs.",
                    "out_date": out.strftime("%B %Y"),
                }
    return render_template_string(PAGE, form=form, result=result, error=error)


if __name__ == "__main__":
    app.run()
    