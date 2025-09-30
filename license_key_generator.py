import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import time
import json
import random
from datetime import datetime, timedelta
import string

# Expiration mapping (days or None for lifetime)
EXPIRATION_MAP = {
    "daily": 1,
    "weekly": 7,
    "monthly": 30,
    "lifetime": None
}

# Human-readable / stylized tier token to appear inside the license key
TIER_TOKEN = {
    "daily": "DAY",
    "weekly": "WEEK",
    "monthly": "30D",
    "lifetime": "L1f3tim3"
}

# Keep a set of generated keys to guarantee uniqueness during the program run.
generated_keys = set()

def _load_existing_keys_from_output():
    """
    Attempt to parse the JSON currently in the output_text widget and add any existing keys
    to generated_keys so we don't accidentally duplicate across multiple generates / runs.
    """
    global generated_keys
    try:
        raw = output_text.get("1.0", tk.END).strip()
        if not raw:
            return
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            for k in parsed.keys():
                generated_keys.add(k)
    except Exception:
        # If output area contains non-JSON, ignore silently — we only try best-effort.
        pass

def random_segment(length=4):
    """Return a random alphanumeric segment (upper-case letters + digits)."""
    choices = string.ascii_uppercase + string.digits
    return ''.join(random.choices(choices, k=length))

def make_key(tier):
    """
    Construct a key in the format:
       SBMenu-<TIER_TOKEN>-<SEG1>-<SEG2>-<SEG3>
    where SEG# are random uppercase/digit groups.
    Guarantees uniqueness by checking generated_keys set.
    """
    prefix = "SBMenu"
    tier_token = TIER_TOKEN.get(tier, tier.upper())

    # We'll try until we find a unique one (space of keys extremely large; collisions highly unlikely)
    while True:
        seg1 = random_segment(4)
        seg2 = random_segment(4)
        seg3 = random_segment(4)
        key = f"{prefix}-{tier_token}-{seg1}-{seg2}-{seg3}"
        if key not in generated_keys:
            generated_keys.add(key)
            return key

def generate_key_entry(tier):
    """Return (key_string, metadata_dict) for one license."""
    key = make_key(tier)
    issued_at = int(time.time())
    now = datetime.now()

    if EXPIRATION_MAP[tier] is None:
        note = f"Issued on {now.strftime('%b %d, %Y')}. Lifetime key."
    else:
        expires = now + timedelta(days=EXPIRATION_MAP[tier])
        note = f"Issued on {now.strftime('%b %d, %Y')}. Expires on {expires.strftime('%b %d, %Y')} ({EXPIRATION_MAP[tier]} days)."

    details = {
        "tier": tier,
        "issued_at": issued_at,
        "note": note
    }
    return key, details

def generate_keys():
    # Update our generated_keys with anything already present in the output area so we avoid duplicates across runs
    _load_existing_keys_from_output()

    tier = tier_var.get()
    try:
        amount = int(amount_entry.get())
        if amount <= 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Error", "Please enter a valid positive number of keys.")
        return

    # Safety cap to avoid infinite loops (very large numbers are allowed but we add a reasonable guard)
    MAX_BATCH = 10000
    if amount > MAX_BATCH:
        if not messagebox.askyesno("Confirm", f"You asked for {amount} keys. That's a lot — generate {MAX_BATCH} instead?"):
            return
        amount = MAX_BATCH

    # Collect keys into existing JSON if present
    output_data = {}
    try:
        existing_raw = output_text.get("1.0", tk.END).strip()
        if existing_raw:
            parsed = json.loads(existing_raw)
            if isinstance(parsed, dict):
                output_data.update(parsed)
    except Exception:
        # If the output area isn't valid JSON, we'll overwrite it with fresh JSON
        output_data = {}

    for _ in range(amount):
        key, details = generate_key_entry(tier)
        output_data[key] = details

    output_text.delete("1.0", tk.END)
    output_text.insert(tk.END, json.dumps(output_data, indent=2))

def save_keys():
    data = output_text.get("1.0", tk.END).strip()
    if not data:
        messagebox.showwarning("Warning", "No keys to save.")
        return

    file = filedialog.asksaveasfilename(defaultextension=".json",
                                        filetypes=[("JSON Files", "*.json")])
    if file:
        with open(file, "w", encoding="utf-8") as f:
            f.write(data)
        messagebox.showinfo("Saved", f"Keys saved to {file}")

# ---------------------------
# UI Setup
# ---------------------------
root = tk.Tk()
root.title("SBMenu Key Generator")
root.geometry("740x560")
root.configure(bg="black")

style = ttk.Style(root)
style.theme_use("clam")
style.configure("TLabel", background="black", foreground="red", font=("Arial", 12))
style.configure("TButton", background="red", foreground="black", font=("Arial", 12, "bold"))
style.configure("TCombobox", fieldbackground="black", background="red", foreground="white")

# Tier selection
ttk.Label(root, text="Select Tier:").pack(pady=(12, 2))
tier_var = tk.StringVar(value="weekly")
tier_box = ttk.Combobox(root, textvariable=tier_var, values=list(EXPIRATION_MAP.keys()), state="readonly")
tier_box.pack()

# Amount entry
ttk.Label(root, text="Number of Keys:").pack(pady=(12, 2))
amount_entry = ttk.Entry(root)
amount_entry.pack()

# Buttons
btn_frame = tk.Frame(root, bg="black")
btn_frame.pack(pady=12)
ttk.Button(btn_frame, text="Generate Keys", command=generate_keys).grid(row=0, column=0, padx=6)
ttk.Button(btn_frame, text="Save to JSON", command=save_keys).grid(row=0, column=1, padx=6)

# Output (monospace)
output_text = tk.Text(root, height=18, width=92, bg="black", fg="red", insertbackground="red", font=("Courier", 10))
output_text.pack(pady=6, padx=8)

# Fill example usage tooltip / label
example = "Example key format: SBMenu-L1f3tim3-7GHT-2S9K-NT4Q (tier token is inside the key)."
ttk.Label(root, text=example).pack(pady=(4, 12))

root.mainloop()
