import tkinter as tk
from tkinter import ttk, messagebox
import ipaddress
import random
import math

# ----------------------------
# Helper functions (IPv4 only)
# ----------------------------

def parse_ip_cidr(ip_str, cidr_str):
    """Parse IP and CIDR and return IPv4Interface, with validation."""
    ip_str = ip_str.strip()
    cidr_str = cidr_str.strip().lstrip('/')  # allow "/24" or "24"
    if not cidr_str.isdigit():
        raise ValueError("CIDR must be an integer from 0 to 32.")
    prefix = int(cidr_str)
    if prefix < 0 or prefix > 32:
        raise ValueError("CIDR prefix must be between 0 and 32.")
    try:
        iface = ipaddress.IPv4Interface(f"{ip_str}/{prefix}")
    except Exception:
        raise ValueError("Invalid IPv4 address.")
    return iface

def subnet_stats_from_interface(iface: ipaddress.IPv4Interface):
    """Return key subnet info for a given IPv4Interface."""
    net = iface.network
    network_id = net.network_address
    broadcast = net.broadcast_address
    prefix = net.prefixlen
    total_addresses = net.num_addresses

    # Usable host count: classical rules
    if prefix <= 30:
        usable_hosts = max(0, total_addresses - 2)
        first_usable = ipaddress.IPv4Address(int(network_id) + 1)
        last_usable = ipaddress.IPv4Address(int(broadcast) - 1)
    elif prefix == 31:
        # RFC 3021: /31 point-to-point, both addresses usable
        usable_hosts = 2
        first_usable = network_id
        last_usable = broadcast
    else:  # /32
        usable_hosts = 1
        first_usable = network_id
        last_usable = network_id

    mask = net.netmask
    wildcard = ipaddress.IPv4Address(int(ipaddress.IPv4Address("255.255.255.255")) - int(mask))

    # Next network: add block size to network_id (wrap handled by ipaddress)
    block_size = 2 ** (32 - prefix)
    next_network_addr_int = int(network_id) + block_size
    if next_network_addr_int <= int(ipaddress.IPv4Address("255.255.255.255")):
        next_network = ipaddress.IPv4Network((next_network_addr_int, prefix))
    else:
        next_network = None  # no next network in IPv4 space

    return {
        "network": net,
        "network_id": network_id,
        "first_usable": first_usable,
        "last_usable": last_usable,
        "broadcast": broadcast,
        "mask": mask,
        "wildcard": wildcard,
        "prefix": prefix,
        "total_addresses": total_addresses,
        "usable_hosts": usable_hosts,
        "next_network": next_network,
    }

def smallest_prefix_for_hosts(required_hosts: int):
    """Find the smallest CIDR that supports required_hosts (usable), applying classic rules.
    Returns prefix, usable_hosts, total_addresses.
    """
    if required_hosts <= 0:
        raise ValueError("Required hosts must be positive.")
    # Special cases
    if required_hosts == 1:
        return 32, 1, 1
    if required_hosts == 2:
        return 31, 2, 2

    # For usable_hosts >= required, usable = 2^(host_bits) - 2
    # Find minimal host_bits such that 2^host_bits - 2 >= required_hosts
    host_bits = 2
    while (2 ** host_bits) - 2 < required_hosts:
        host_bits += 1
        if host_bits > 32:
            raise ValueError("Host requirement exceeds IPv4 address space.")
    prefix = 32 - host_bits
    total = 2 ** host_bits
    usable = total - 2
    return prefix, usable, total

def format_ip(ip):
    return str(ip) if ip is not None else "N/A"

def random_interface(min_prefix=20, max_prefix=30):
    """Generate a random IPv4Interface suitable for practice."""
    prefix = random.randint(min_prefix, max_prefix)
    # Random private ranges for practicality
    private_blocks = [
        ipaddress.IPv4Network("10.0.0.0/8"),
        ipaddress.IPv4Network("172.16.0.0/12"),
        ipaddress.IPv4Network("192.168.0.0/16"),
    ]
    block = random.choice(private_blocks)
    # Choose a random network within the block with given prefix
    # Get a random network_id aligned to prefix
    host_bits = 32 - prefix
    block_start = int(block.network_address)
    block_end = int(block.broadcast_address)
    # Compute number of available blocks of this size in the chosen private block
    block_size = 2 ** host_bits
    num_blocks = (block_end - block_start + 1) // block_size
    start_aligned = block_start + random.randint(0, num_blocks - 1) * block_size
    net = ipaddress.IPv4Network((start_aligned, prefix))
    # Pick a random IP inside net
    rand_offset = random.randint(0, net.num_addresses - 1)
    ip = ipaddress.IPv4Address(int(net.network_address) + rand_offset)
    return ipaddress.IPv4Interface(f"{ip}/{prefix}")

# ----------------------------
# Color palette and constants
# ----------------------------

COLORS = {
    "bg_dark": "#1a1a2e",
    "bg_medium": "#16213e",
    "bg_card": "#1e1e3a",
    "bg_entry": "#0f0f23",
    "bg_button": "#0d7377",
    "bg_button_hover": "#14a3a8",
    "accent": "#00d4aa",
    "accent_bright": "#0ff",
    "text_primary": "#e8e8f0",
    "text_secondary": "#a0a0b0",
    "text_muted": "#6a6a80",
    "border": "#2a2a4a",
    "correct": "#00e676",
    "incorrect": "#ff5252",
    "info": "#64b5f6",
    "row_alt": "#1a1a36",
    "tab_bg": "#12122a",
    "tab_active": "#1e1e3a",
    "gap_color": "#00d4aa",
    "subnet_color": "#e0e0e0",
}

FONTS = {
    "brand": ("Segoe UI", 28, "bold"),
    "subtitle": ("Segoe UI", 12),
    "heading": ("Segoe UI", 13, "bold"),
    "body": ("Segoe UI", 11),
    "body_bold": ("Segoe UI", 11, "bold"),
    "mono": ("Consolas", 11),
    "mono_large": ("Consolas", 12),
    "feedback": ("Segoe UI", 12, "bold"),
    "small": ("Segoe UI", 10),
    "tab": ("Segoe UI", 11, "bold"),
}


# ----------------------------
# Custom styled widgets
# ----------------------------

class StyledButton(tk.Canvas):
    """A custom flat button with hover effects."""
    def __init__(self, parent, text="", command=None, width=140, height=36,
                 bg=None, hover_bg=None,
                 fg=None, font=None, **kwargs):
        bg = bg or COLORS["bg_button"]
        hover_bg = hover_bg or COLORS["bg_button_hover"]
        fg = fg or COLORS["text_primary"]
        font = font or FONTS["body_bold"]
        parent_bg = COLORS["bg_dark"]
        try:
            parent_bg = parent.cget("bg")
        except Exception:
            pass
        super().__init__(parent, width=width, height=height,
                         bg=parent_bg,
                         highlightthickness=0, bd=0, **kwargs)
        self._cmd = command
        self._bg = bg
        self._hover_bg = hover_bg
        self._fg = fg
        self._btn_w = width
        self._btn_h = height
        self._text = text
        self._font = font
        self._hovered = False

        self._draw()

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _draw(self):
        self.delete("all")
        fill = self._hover_bg if self._hovered else self._bg
        r = 6
        w, h = self._btn_w, self._btn_h
        # Rounded rectangle via arcs and rectangles
        self.create_arc(0, 0, 2*r, 2*r, start=90, extent=90, fill=fill, outline=fill)
        self.create_arc(w-2*r, 0, w, 2*r, start=0, extent=90, fill=fill, outline=fill)
        self.create_arc(0, h-2*r, 2*r, h, start=180, extent=90, fill=fill, outline=fill)
        self.create_arc(w-2*r, h-2*r, w, h, start=270, extent=90, fill=fill, outline=fill)
        self.create_rectangle(r, 0, w-r, h, fill=fill, outline=fill)
        self.create_rectangle(0, r, w, h-r, fill=fill, outline=fill)
        self.create_text(w//2, h//2, text=self._text, fill=self._fg, font=self._font)

    def _on_enter(self, e):
        self._hovered = True
        self._draw()

    def _on_leave(self, e):
        self._hovered = False
        self._draw()

    def _on_click(self, e):
        if self._cmd:
            self._cmd()


class StyledEntry(tk.Entry):
    """A dark-themed entry field."""
    def __init__(self, parent, width=20, readonly=False, font=None, **kwargs):
        font = font or FONTS["mono"]
        state = "readonly" if readonly else "normal"
        super().__init__(
            parent,
            width=width,
            font=font,
            bg=COLORS["bg_entry"],
            fg=COLORS["text_primary"],
            insertbackground=COLORS["accent"],
            selectbackground=COLORS["accent"],
            selectforeground=COLORS["bg_dark"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
            state=state,
            readonlybackground=COLORS["bg_card"],
            bd=4,
            **kwargs,
        )


# ----------------------------
# Tkinter App
# ----------------------------

class SubnetApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Subnetically")
        self.geometry("1100x750")
        self.minsize(1000, 700)
        self.configure(bg=COLORS["bg_dark"])

        # Configure ttk styles for the notebook
        self._configure_styles()

        # Header
        self._build_header()

        # Notebook
        self.notebook = ttk.Notebook(self, style="Dark.TNotebook")
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

        self._build_calculator_tab()
        self._build_host_to_cidr_tab()
        self._build_practice1_tab()
        self._build_practice2_tab()

    def _configure_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        # Notebook style
        style.configure("Dark.TNotebook", background=COLORS["bg_dark"], borderwidth=0)
        style.configure("Dark.TNotebook.Tab",
                        background=COLORS["tab_bg"],
                        foreground=COLORS["text_secondary"],
                        padding=[18, 10],
                        font=FONTS["tab"],
                        borderwidth=0)
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", COLORS["tab_active"])],
                  foreground=[("selected", COLORS["accent"])],
                  expand=[("selected", [0, 0, 0, 2])])
        # Remove the dotted focus indicator on tabs
        style.layout("Dark.TNotebook.Tab", [
            ("Notebook.tab", {"sticky": "nswe", "children": [
                ("Notebook.padding", {"side": "top", "sticky": "nswe", "children": [
                    ("Notebook.label", {"side": "top", "sticky": ""})
                ]})
            ]})
        ])

    def _build_header(self):
        header = tk.Frame(self, bg=COLORS["bg_dark"], height=80)
        header.pack(fill=tk.X, padx=16, pady=(16, 8))
        header.pack_propagate(False)

        title_label = tk.Label(
            header,
            text="SUBNETICALLY",
            font=FONTS["brand"],
            fg=COLORS["accent"],
            bg=COLORS["bg_dark"],
        )
        title_label.pack(anchor="w")

        subtitle_label = tk.Label(
            header,
            text="IPv4 Subnet Calculator & Practice Tool",
            font=FONTS["subtitle"],
            fg=COLORS["text_secondary"],
            bg=COLORS["bg_dark"],
        )
        subtitle_label.pack(anchor="w")

    def _make_dark_frame(self, parent):
        """Create a dark-themed frame for use as a tab page."""
        f = tk.Frame(parent, bg=COLORS["bg_dark"])
        return f

    def _make_section(self, parent, title, fill=tk.X, expand=False, padx=16, pady=(12, 6)):
        """Create a styled section card with a title."""
        container = tk.Frame(parent, bg=COLORS["bg_card"], highlightbackground=COLORS["border"],
                             highlightthickness=1, bd=0)
        container.pack(fill=fill, expand=expand, padx=padx, pady=pady)

        title_bar = tk.Frame(container, bg=COLORS["bg_card"])
        title_bar.pack(fill=tk.X, padx=16, pady=(12, 4))

        tk.Label(
            title_bar,
            text=title,
            font=FONTS["heading"],
            fg=COLORS["accent"],
            bg=COLORS["bg_card"],
        ).pack(anchor="w")

        # Separator line
        sep = tk.Frame(container, bg=COLORS["border"], height=1)
        sep.pack(fill=tk.X, padx=16, pady=(4, 8))

        content = tk.Frame(container, bg=COLORS["bg_card"])
        content.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 14))

        return content

    def _make_label(self, parent, text, font=None, fg=None, **kwargs):
        font = font or FONTS["body"]
        fg = fg or COLORS["text_secondary"]
        lbl = tk.Label(parent, text=text, font=font, fg=fg, bg=parent.cget("bg"), **kwargs)
        return lbl

    # ----------------------------
    # Tab 1: Calculator (IP + CIDR)
    # ----------------------------
    def _build_calculator_tab(self):
        frame = self._make_dark_frame(self.notebook)
        self.notebook.add(frame, text="  Subnet Calculator  ")

        inputs_section = self._make_section(frame, "Input", pady=(16, 6))

        input_row = tk.Frame(inputs_section, bg=COLORS["bg_card"])
        input_row.pack(fill=tk.X, pady=(4, 8))

        self._make_label(input_row, "IP Address").pack(side=tk.LEFT, padx=(0, 8))
        self.calc_ip_entry = StyledEntry(input_row, width=18)
        self.calc_ip_entry.pack(side=tk.LEFT, padx=(0, 20))
        self.calc_ip_entry.insert(0, "192.168.10.25")

        self._make_label(input_row, "CIDR Prefix").pack(side=tk.LEFT, padx=(0, 8))
        self.calc_cidr_entry = StyledEntry(input_row, width=8)
        self.calc_cidr_entry.pack(side=tk.LEFT, padx=(0, 20))
        self.calc_cidr_entry.insert(0, "24")

        StyledButton(input_row, text="Calculate", command=self._do_calc, width=120, height=34).pack(side=tk.LEFT, padx=(10, 0))

        # Results section
        results_section = self._make_section(frame, "Results", fill=tk.BOTH, expand=True, pady=(6, 16))

        labels = [
            ("Network ID", "calc_network"),
            ("Netmask", "calc_mask"),
            ("Wildcard Mask", "calc_wildcard"),
            ("First Usable", "calc_first"),
            ("Last Usable", "calc_last"),
            ("Broadcast", "calc_bcast"),
            ("Prefix Length", "calc_prefix"),
            ("Total Addresses", "calc_total"),
            ("Usable Hosts", "calc_usable"),
            ("Next Network", "calc_next"),
        ]

        self.calc_vars = {}
        for i, (title, key) in enumerate(labels):
            row_bg = COLORS["bg_card"] if i % 2 == 0 else COLORS["row_alt"]
            row = tk.Frame(results_section, bg=row_bg)
            row.pack(fill=tk.X, pady=1)

            tk.Label(row, text=title, font=FONTS["body"], fg=COLORS["text_secondary"],
                     bg=row_bg).pack(side=tk.LEFT, padx=(8, 0), pady=6)

            var = tk.StringVar(value="--")
            self.calc_vars[key] = var
            tk.Label(row, textvariable=var, font=FONTS["mono_large"],
                     fg=COLORS["text_primary"], bg=row_bg, anchor="e").pack(
                side=tk.RIGHT, padx=(0, 12), pady=6)

        tip_frame = tk.Frame(results_section, bg=COLORS["bg_card"])
        tip_frame.pack(fill=tk.X, pady=(8, 0))
        tk.Label(
            tip_frame,
            text="Note: /31 treats both addresses as usable (RFC 3021); /32 is a single host.",
            font=FONTS["small"],
            fg=COLORS["text_muted"],
            bg=COLORS["bg_card"],
        ).pack(anchor="w", padx=8)

    def _do_calc(self):
        try:
            iface = parse_ip_cidr(self.calc_ip_entry.get(), self.calc_cidr_entry.get())
            stats = subnet_stats_from_interface(iface)
            self.calc_vars["calc_network"].set(str(stats["network"]))
            self.calc_vars["calc_mask"].set(str(stats["mask"]))
            self.calc_vars["calc_wildcard"].set(str(stats["wildcard"]))
            self.calc_vars["calc_first"].set(format_ip(stats["first_usable"]))
            self.calc_vars["calc_last"].set(format_ip(stats["last_usable"]))
            self.calc_vars["calc_bcast"].set(format_ip(stats["broadcast"]))
            self.calc_vars["calc_prefix"].set(str(stats["prefix"]))
            self.calc_vars["calc_total"].set(str(stats["total_addresses"]))
            self.calc_vars["calc_usable"].set(str(stats["usable_hosts"]))
            self.calc_vars["calc_next"].set(str(stats["next_network"]) if stats["next_network"] else "N/A")
        except Exception as e:
            messagebox.showerror("Input error", str(e))

    # ----------------------------
    # Tab 2: Host requirement -> CIDR with 10% padding
    # ----------------------------
    def _build_host_to_cidr_tab(self):
        frame = self._make_dark_frame(self.notebook)
        self.notebook.add(frame, text="  Hosts to CIDR (+10%)  ")

        inputs_section = self._make_section(frame, "Host Requirement", pady=(16, 6))

        input_row = tk.Frame(inputs_section, bg=COLORS["bg_card"])
        input_row.pack(fill=tk.X, pady=(4, 8))

        self._make_label(input_row, "Required Hosts").pack(side=tk.LEFT, padx=(0, 8))
        self.hosts_entry = StyledEntry(input_row, width=14)
        self.hosts_entry.pack(side=tk.LEFT, padx=(0, 20))
        self.hosts_entry.insert(0, "100")

        StyledButton(input_row, text="Suggest CIDR", command=self._do_hosts_to_cidr, width=140, height=34).pack(side=tk.LEFT, padx=(10, 0))

        results_section = self._make_section(frame, "Recommendation", fill=tk.BOTH, expand=True, pady=(6, 16))

        self.hosts_vars = {
            "padded": tk.StringVar(value="--"),
            "prefix": tk.StringVar(value="--"),
            "usable": tk.StringVar(value="--"),
            "total": tk.StringVar(value="--"),
            "mask": tk.StringVar(value="--"),
            "example": tk.StringVar(value="--"),
        }

        rows = [
            ("Required (with +10% padding)", "padded"),
            ("Suggested CIDR Prefix", "prefix"),
            ("Netmask", "mask"),
            ("Total Addresses", "total"),
            ("Usable Hosts", "usable"),
            ("Example Network", "example"),
        ]
        for i, (label, key) in enumerate(rows):
            row_bg = COLORS["bg_card"] if i % 2 == 0 else COLORS["row_alt"]
            row = tk.Frame(results_section, bg=row_bg)
            row.pack(fill=tk.X, pady=1)

            tk.Label(row, text=label, font=FONTS["body"], fg=COLORS["text_secondary"],
                     bg=row_bg).pack(side=tk.LEFT, padx=(8, 0), pady=6)

            tk.Label(row, textvariable=self.hosts_vars[key], font=FONTS["mono_large"],
                     fg=COLORS["text_primary"], bg=row_bg, anchor="e").pack(
                side=tk.RIGHT, padx=(0, 12), pady=6)

    def _do_hosts_to_cidr(self):
        try:
            req = int(self.hosts_entry.get().strip())
            if req <= 0:
                raise ValueError("Required hosts must be positive.")
            padded = math.ceil(req * 1.10)
            prefix, usable, total = smallest_prefix_for_hosts(padded)
            mask = ipaddress.IPv4Network(f"0.0.0.0/{prefix}").netmask
            # Create example network starting at 10.0.0.0
            example_net = ipaddress.IPv4Network((int(ipaddress.IPv4Address("10.0.0.0")), prefix))

            self.hosts_vars["padded"].set(f"{padded}")
            self.hosts_vars["prefix"].set(f"/{prefix}")
            self.hosts_vars["mask"].set(str(mask))
            self.hosts_vars["total"].set(str(total))
            self.hosts_vars["usable"].set(str(usable))
            self.hosts_vars["example"].set(str(example_net))
        except Exception as e:
            messagebox.showerror("Input error", str(e))

    # ----------------------------
    # Tab 3: Practice mode 1
    # ----------------------------
    def _build_practice1_tab(self):
        frame = self._make_dark_frame(self.notebook)
        self.notebook.add(frame, text="  Practice 1  ")

        # Info bar
        info_bar = tk.Frame(frame, bg=COLORS["bg_medium"])
        info_bar.pack(fill=tk.X, padx=16, pady=(16, 8))
        tk.Label(
            info_bar,
            text="Given a random IP/CIDR, solve for: Network ID, First Host, Last Host, Broadcast, Next Network.",
            font=FONTS["body"],
            fg=COLORS["text_secondary"],
            bg=COLORS["bg_medium"],
            wraplength=1000,
            justify="left",
        ).pack(padx=14, pady=10, anchor="w")

        # Question section
        q_section = self._make_section(frame, "Question", pady=(4, 6))
        q_row = tk.Frame(q_section, bg=COLORS["bg_card"])
        q_row.pack(fill=tk.X, pady=(4, 4))

        self._make_label(q_row, "Target IP/CIDR:").pack(side=tk.LEFT, padx=(0, 8))
        self.p1_q_var = tk.StringVar(value="")
        StyledEntry(q_row, width=24, readonly=True, textvariable=self.p1_q_var).pack(side=tk.LEFT, padx=(0, 16))

        self.p1_new_btn = StyledButton(q_row, text="New Question", command=self._p1_new_question,
                                       width=140, height=34)
        self.p1_new_btn.pack(side=tk.LEFT, padx=(10, 0))

        # Answers section
        a_section = self._make_section(frame, "Your Answers", fill=tk.BOTH, expand=True, pady=(6, 8))

        self.p1_entries = {}
        fields = [
            ("Network ID:", "network"),
            ("First Host:", "first"),
            ("Last Host:", "last"),
            ("Broadcast:", "broadcast"),
            ("Next Network:", "nextnet"),
        ]
        for i, (label, key) in enumerate(fields):
            row = tk.Frame(a_section, bg=COLORS["bg_card"])
            row.pack(fill=tk.X, pady=3)

            lbl = self._make_label(row, label, fg=COLORS["text_secondary"])
            lbl.configure(width=22, anchor="e")
            lbl.pack(side=tk.LEFT, padx=(0, 8))

            e = StyledEntry(row, width=32)
            e.pack(side=tk.LEFT, padx=(0, 10))
            self.p1_entries[key] = e

        # Buttons row
        btn_row = tk.Frame(a_section, bg=COLORS["bg_card"])
        btn_row.pack(fill=tk.X, pady=(10, 4))

        StyledButton(btn_row, text="Check Answers", command=self._p1_check,
                     width=150, height=34).pack(side=tk.LEFT, padx=(0, 12))
        StyledButton(btn_row, text="Show Solution", command=self._p1_show_solution,
                     width=150, height=34,
                     bg="#3a3a5c", hover_bg="#4a4a6c").pack(side=tk.LEFT, padx=(0, 12))

        self.p1_feedback = tk.Label(
            a_section,
            text="",
            font=FONTS["feedback"],
            fg=COLORS["info"],
            bg=COLORS["bg_card"],
            anchor="w",
            justify="left",
        )
        self.p1_feedback.pack(fill=tk.X, pady=(8, 4))

        self.p1_current = None
        self._p1_new_question()

    def _p1_new_question(self):
        iface = random_interface(min_prefix=20, max_prefix=30)
        self.p1_current = subnet_stats_from_interface(iface)
        self.p1_q_var.set(str(iface))
        self.p1_feedback.config(text="", fg=COLORS["info"])
        for e in self.p1_entries.values():
            e.config(state="normal")
            e.delete(0, tk.END)

    def _p1_check(self):
        if not self.p1_current:
            return
        stats = self.p1_current
        correct = {
            "network": str(stats["network_id"]),
            "first": str(stats["first_usable"]),
            "last": str(stats["last_usable"]),
            "broadcast": str(stats["broadcast"]),
            "nextnet": str(stats["next_network"].network_address) if stats["next_network"] else "N/A",
        }
        wrong = []
        for key, entry in self.p1_entries.items():
            user = entry.get().strip()
            if user != correct[key]:
                wrong.append(f"{key}: expected {correct[key]}, got {user or '(blank)'}")
        if wrong:
            self.p1_feedback.config(text="Incorrect:\n- " + "\n- ".join(wrong), fg=COLORS["incorrect"])
        else:
            self.p1_feedback.config(text="All correct. Nice work.", fg=COLORS["correct"])

    def _p1_show_solution(self):
        if not self.p1_current:
            return
        stats = self.p1_current
        solutions = {
            "network": str(stats["network_id"]),
            "first": str(stats["first_usable"]),
            "last": str(stats["last_usable"]),
            "broadcast": str(stats["broadcast"]),
            "nextnet": str(stats["next_network"].network_address) if stats["next_network"] else "N/A",
        }
        for key, entry in self.p1_entries.items():
            entry.config(state="normal")
            entry.delete(0, tk.END)
            entry.insert(0, solutions[key])
        self.p1_feedback.config(text="Solution filled.", fg=COLORS["info"])

    # ----------------------------
    # Tab 4: Practice mode 2 (DHCP-style gap fitting, alignment-aware, one correct answer)
    # ----------------------------
    def _build_practice2_tab(self):
        frame = self._make_dark_frame(self.notebook)
        self.notebook.add(frame, text="  Practice 2  ")

        # Info bar
        info_bar = tk.Frame(frame, bg=COLORS["bg_medium"])
        info_bar.pack(fill=tk.X, padx=16, pady=(16, 8))
        tk.Label(
            info_bar,
            text="Allocated subnets are shown below (15-16 entries, sorted). "
                 "Your task: pick the ONE gap where the candidate CIDR size can fit, "
                 "respecting both space and subnet boundary alignment.",
            font=FONTS["body"],
            fg=COLORS["text_secondary"],
            bg=COLORS["bg_medium"],
            wraplength=1000,
            justify="left",
        ).pack(padx=14, pady=10, anchor="w")

        # Main content area
        content_area = tk.Frame(frame, bg=COLORS["bg_dark"])
        content_area.pack(fill=tk.BOTH, expand=True, padx=16, pady=(4, 8))

        # Left panel: Allocated subnets list
        left_section = tk.Frame(content_area, bg=COLORS["bg_card"],
                                highlightbackground=COLORS["border"], highlightthickness=1)
        left_section.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        left_title_bar = tk.Frame(left_section, bg=COLORS["bg_card"])
        left_title_bar.pack(fill=tk.X, padx=16, pady=(12, 4))
        tk.Label(left_title_bar, text="Allocated Subnets (sorted)",
                 font=FONTS["heading"], fg=COLORS["accent"],
                 bg=COLORS["bg_card"]).pack(anchor="w")
        tk.Frame(left_section, bg=COLORS["border"], height=1).pack(fill=tk.X, padx=16, pady=(4, 8))

        list_frame = tk.Frame(left_section, bg=COLORS["bg_card"])
        list_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        self.p2_scroll = tk.Scrollbar(list_frame, orient="vertical",
                                      bg=COLORS["bg_card"], troughcolor=COLORS["bg_dark"],
                                      highlightbackground=COLORS["bg_card"], bd=0)
        self.p2_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.p2_list = tk.Listbox(
            list_frame,
            height=20,
            font=FONTS["mono"],
            bg=COLORS["bg_card"],
            fg=COLORS["subnet_color"],
            selectbackground=COLORS["accent"],
            selectforeground=COLORS["bg_dark"],
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
            relief="flat",
            bd=4,
            yscrollcommand=self.p2_scroll.set,
        )
        self.p2_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.p2_scroll.configure(command=self.p2_list.yview)

        # Right panel: Candidate CIDR
        right_section = tk.Frame(content_area, bg=COLORS["bg_card"],
                                 highlightbackground=COLORS["border"], highlightthickness=1,
                                 width=200)
        right_section.pack(side=tk.LEFT, fill=tk.Y, padx=(8, 0))
        right_section.pack_propagate(False)

        right_title_bar = tk.Frame(right_section, bg=COLORS["bg_card"])
        right_title_bar.pack(fill=tk.X, padx=16, pady=(12, 4))
        tk.Label(right_title_bar, text="Candidate",
                 font=FONTS["heading"], fg=COLORS["accent"],
                 bg=COLORS["bg_card"]).pack(anchor="w")
        tk.Frame(right_section, bg=COLORS["border"], height=1).pack(fill=tk.X, padx=16, pady=(4, 12))

        tk.Label(right_section, text="CIDR Size:", font=FONTS["body"],
                 fg=COLORS["text_secondary"], bg=COLORS["bg_card"]).pack(padx=16, pady=(8, 4))

        self.p2_candidate_var = tk.StringVar(value="")
        self.p2_candidate_display = tk.Label(
            right_section,
            textvariable=self.p2_candidate_var,
            font=("Consolas", 24, "bold"),
            fg=COLORS["accent_bright"],
            bg=COLORS["bg_card"],
        )
        self.p2_candidate_display.pack(padx=16, pady=(4, 20))

        tk.Label(right_section, text="Select the gap\nwhere this CIDR\ncan fit.",
                 font=FONTS["small"], fg=COLORS["text_muted"],
                 bg=COLORS["bg_card"], justify="center").pack(padx=16, pady=(10, 0))

        # Button row at bottom
        btn_row = tk.Frame(frame, bg=COLORS["bg_dark"])
        btn_row.pack(fill=tk.X, padx=16, pady=(4, 4))

        StyledButton(btn_row, text="New Question", command=self._p2_new_question,
                     width=150, height=36).pack(side=tk.LEFT, padx=(0, 12))
        StyledButton(btn_row, text="Check Selection", command=self._p2_check,
                     width=160, height=36).pack(side=tk.LEFT, padx=(0, 12))
        StyledButton(btn_row, text="Show Solution", command=self._p2_show_solution,
                     width=150, height=36,
                     bg="#3a3a5c", hover_bg="#4a4a6c").pack(side=tk.LEFT, padx=(0, 12))

        self.p2_feedback = tk.Label(
            frame,
            text="",
            font=FONTS["feedback"],
            fg=COLORS["info"],
            bg=COLORS["bg_dark"],
            anchor="w",
        )
        self.p2_feedback.pack(fill=tk.X, padx=16, pady=(4, 12))

        # Internal state
        self.p2_allocations = []
        self.p2_candidate_prefix = None
        self.p2_correct_gap = None

        self._p2_new_question()

    def _generate_allocations_block(self, base="10.0.0.0/20", count=16):
        """Generate non-overlapping allocations inside a /20, with /24-/31 sizes."""
        base_net = ipaddress.IPv4Network(base)
        allocations = []
        attempts = 0
        while len(allocations) < count and attempts < 5000:
            pfx = random.randint(24, 31)
            candidates = list(base_net.subnets(new_prefix=pfx))
            cand = random.choice(candidates)
            if all(not cand.overlaps(a) for a in allocations):
                allocations.append(cand)
            attempts += 1
        allocations.sort(key=lambda n: int(n.network_address))
        return allocations, base_net

    def _gap_can_fit_aligned(self, gap_start, gap_end, prefix):
        """Check if a subnet of given prefix can fit in gap with proper alignment."""
        block_size = 2 ** (32 - prefix)
        # Find the first aligned start >= gap_start
        start = gap_start if gap_start % block_size == 0 else gap_start + (block_size - (gap_start % block_size))
        if start + block_size - 1 <= gap_end:
            return True
        return False

    def _p2_colorize_list(self):
        """Apply per-line coloring to the listbox: subnets in one color, gaps in accent."""
        for i in range(self.p2_list.size()):
            text = self.p2_list.get(i)
            if text.startswith("--- gap"):
                self.p2_list.itemconfig(i, fg=COLORS["gap_color"], selectforeground=COLORS["bg_dark"])
            else:
                self.p2_list.itemconfig(i, fg=COLORS["subnet_color"], selectforeground=COLORS["bg_dark"])

    def _p2_new_question(self):
        self.p2_list.delete(0, tk.END)
        self.p2_feedback.config(text="", fg=COLORS["info"])

        # Keep regenerating until we have exactly one valid gap
        for attempt in range(200):
            self.p2_allocations, base_net = self._generate_allocations_block(count=16)
            if not self.p2_allocations:
                continue

            self.p2_candidate_prefix = random.randint(24, 31)
            self.p2_candidate_var.set(f"/{self.p2_candidate_prefix}")

            valid_gaps = []

            # Populate listbox with allocations and gap markers
            self.p2_list.delete(0, tk.END)
            for i, net in enumerate(self.p2_allocations):
                self.p2_list.insert(tk.END, str(net))
                # Insert a gap marker after each allocation
                gap_start = int(net.broadcast_address) + 1
                gap_end = int(self.p2_allocations[i+1].network_address) - 1 if i < len(self.p2_allocations)-1 else int(base_net.broadcast_address) - 1
                if gap_end >= gap_start:
                    gap_label = f"--- gap {i} ---"
                    self.p2_list.insert(tk.END, gap_label)
                    if self._gap_can_fit_aligned(gap_start, gap_end, self.p2_candidate_prefix):
                        valid_gaps.append(gap_label)

            if len(valid_gaps) == 1:
                self.p2_correct_gap = valid_gaps[0]
                self._p2_colorize_list()
                return  # success

        self.p2_feedback.config(text="Failed to generate a valid question. Try again.", fg=COLORS["incorrect"])

    def _p2_check(self):
        sel = self.p2_list.curselection()
        if not sel:
            messagebox.showwarning("No selection", "Please select a gap from the list.")
            return
        idx = sel[0]
        text = self.p2_list.get(idx)
        if not text.startswith("--- gap"):
            self.p2_feedback.config(text="Please select a gap line, not an allocation.", fg=COLORS["incorrect"])
            return
        if text == self.p2_correct_gap:
            self.p2_feedback.config(text=f"Correct! A /{self.p2_candidate_prefix} fits in {text}.", fg=COLORS["correct"])
        else:
            self.p2_feedback.config(text=f"Incorrect. A /{self.p2_candidate_prefix} does not fit in {text}.", fg=COLORS["incorrect"])

    def _p2_show_solution(self):
        if not self.p2_correct_gap:
            return
        self.p2_list.selection_clear(0, tk.END)
        for i in range(self.p2_list.size()):
            text = self.p2_list.get(i)
            if text == self.p2_correct_gap:
                self.p2_list.selection_set(i)
                self.p2_list.see(i)
                self.p2_feedback.config(
                    text=f"Solution: A /{self.p2_candidate_prefix} fits only in {self.p2_correct_gap}.",
                    fg=COLORS["info"],
                )
                break

# ----------------------------
# Main
# ----------------------------

if __name__ == "__main__":
    app = SubnetApp()
    app.mainloop()
