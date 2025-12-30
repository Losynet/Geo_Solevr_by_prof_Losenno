import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Wedge
import random

# --- CONFIGURAZIONE ---
st.set_page_config(page_title="GeoSolver Ultimate v48 (Final Refined)", layout="wide", initial_sidebar_state="expanded")

# --- INIZIALIZZAZIONE SESSION STATE ---
keys_to_init = [
    'interactive_mode', 'step_index', 'master_plan', 
    'quiz_options', 'strategy_solved', 'strategy_data', 'engine_instance',
    'input_fmt', 'target_fmt', 'chosen_diag_strategy', 
    'current_quiz_options', 'step_sub_state', 'quiz_target_options',
    'current_available_vars', 'user_targets', 'goals_met', 'uploaded_df',
    'fmt_in_box', 'fmt_out_box',
    # Variabili Input (Preservate)
    'in_side_a','in_side_b','in_side_c','in_side_d','in_e','in_f',
    'in_al','in_be','in_ga','in_de', 'in_area', 'last_feedback', 'data_imported',
    # Variabili DMS
    'in_al_d','in_al_m','in_al_s',
    'in_be_d','in_be_m','in_be_s',
    'in_ga_d','in_ga_m','in_ga_s',
    'in_de_d','in_de_m','in_de_s'
]

for k in keys_to_init:
    if k not in st.session_state:
        if k in ['interactive_mode', 'goals_met', 'strategy_solved', 'data_imported']: val = False
        elif k in ['input_fmt', 'target_fmt', 'fmt_in_box', 'fmt_out_box']: val = 'GON (Centesimali)'
        elif k == 'step_index': val = 0
        elif k in ['master_plan', 'user_targets']: val = []
        elif k == 'current_available_vars': val = set()
        elif str(k).startswith('in_'): val = 0.0
        else: val = None
        st.session_state[k] = val

if st.session_state.step_sub_state is None: st.session_state.step_sub_state = 'ask_what'
if st.session_state.input_fmt is None: st.session_state.input_fmt = 'GON (Centesimali)'
if st.session_state.target_fmt is None: st.session_state.target_fmt = 'GON (Centesimali)'

# --- CSS STYLES ---
st.markdown("""
    <style>
        .report-section { background-color: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); margin-bottom: 15px; border-left: 5px solid #1565c0; }
        h3 { color: #0d47a1; font-size: 1.0rem; margin-bottom: 0.6rem; border-bottom: 1px solid #eee; padding-bottom: 4px; text-transform: uppercase; }
        .geo-table { width: 100%; border-collapse: collapse; margin-top: 5px; margin-bottom: 5px; font-size: 0.9rem; }
        .geo-table th { background-color: #e3f2fd; padding: 6px; border: 1px solid #90caf9; text-align: center; font-weight: bold; color: #1565c0; }
        .geo-table td { padding: 6px; border: 1px solid #e0e0e0; text-align: center; font-weight: 500; }
        .katex { font-size: 1.05em !important; }
        div[data-testid="stNumberInput"] input { min-width: 0px; padding-right: 0px; }
        
        .tutor-box { background-color: #e8f5e9; border: 2px solid #66bb6a; border-radius: 10px; padding: 20px; margin-top: 20px; }
        .strategy-box { background-color: #fff3e0; border: 2px solid #ff9800; border-radius: 10px; padding: 20px; margin-top: 20px; }
        .tutor-question { font-size: 1.1rem; font-weight: bold; color: #2e7d32; margin-bottom: 10px; }
        .solved-step { opacity: 0.8; border-left: 5px solid #66bb6a !important; background-color: #f1f8e9 !important; }
        .goal-box { background-color: #e1f5fe; border: 1px solid #0288d1; padding: 10px; border-radius: 5px; margin-bottom: 10px; text-align: center; font-weight: bold; color: #0277bd; }
        
        @media print {
            [data-testid="stSidebar"], [data-testid="stToolbar"], header, footer, .stDeployButton, .stButton, 
            [data-testid="stNumberInput"], [data-testid="stSelectbox"], [data-testid="stMultiSelect"], hr { display: none !important; }
            @page { margin: 0.1cm; size: A4 portrait; }
            body { font-family: 'Helvetica', sans-serif; zoom: 75%; }
            .katex { font-size: 0.9em !important; }
            .katex-display { text-align: left !important; margin-left: 0 !important; }
            .block-container { max-width: 100% !important; padding: 0 !important; }
        }
    </style>
""", unsafe_allow_html=True)

# --- UTILS & CONVERSION ---
def decimal_to_dms_str(decimal_deg):
    d = int(decimal_deg); m_full = abs(decimal_deg - d) * 60
    m = int(m_full); s = (m_full - m) * 60
    s_int = int(round(s))
    if s_int == 60: s_int = 0; m += 1
    if m == 60: m = 0; d += 1
    return f"{d}^\circ {m:02d}' {s_int:02d}''"

def parse_csv_dms(s):
    try:
        if pd.isna(s) or str(s).strip() == '': return 0, 0, 0.0
        parts = str(s).strip().split('.')
        d = int(parts[0]) if len(parts) > 0 else 0
        m = int(parts[1]) if len(parts) > 1 else 0
        s = float(parts[2]) if len(parts) > 2 else 0.0
        return d, m, s
    except: return 0, 0, 0.0

def get_unit_factor(fmt_string):
    if 'GON' in fmt_string: return 'gon'
    if 'DMS' in fmt_string: return 'dms'
    if 'DEG' in fmt_string: return 'deg'
    return 'rad'

def convert_single_val(val, from_u, to_u):
    if val is None or val == 0: return 0.0
    rad = 0.0
    # To Rad
    if from_u == 'gon': rad = val * (np.pi / 200.0)
    elif from_u in ['deg', 'dms']: rad = np.radians(val)
    elif from_u == 'rad': rad = val
    # To Target
    if to_u == 'gon': return rad * (200.0 / np.pi)
    elif to_u in ['deg', 'dms']: return np.degrees(rad)
    elif to_u == 'rad': return rad
    return val

def manual_conversion_callback():
    if st.session_state.fmt_out_box == '-- Seleziona --':
        st.toast("⚠️ Seleziona un formato di destinazione per la conversione.", icon="⚠️")
        return

    u_in = get_unit_factor(st.session_state.fmt_in_box)
    u_out = get_unit_factor(st.session_state.fmt_out_box)
    if u_in == u_out:
        st.toast("ℹ️ I formati di input e output sono identici.", icon="ℹ️")
        return
    
    for k in ['in_al', 'in_be', 'in_ga', 'in_de']:
        # 1. Converti tutto in RADIANTI
        rad_val = 0.0
        if u_in == 'dms':
            d = st.session_state.get(f"{k}_d", 0)
            m = st.session_state.get(f"{k}_m", 0)
            s = st.session_state.get(f"{k}_s", 0.0)
            rad_val = np.radians(d + m/60 + s/3600)
        else:
            val = st.session_state.get(k, 0.0)
            if u_in == 'gon': rad_val = val * (np.pi/200)
            elif u_in == 'deg': rad_val = np.radians(val)
            elif u_in == 'rad': rad_val = val

        # 2. Converti RAD -> Target
        if u_out == 'dms':
            deg = np.degrees(rad_val)
            d = int(deg); m_full = abs(deg - d) * 60
            m = int(m_full); s = (m_full - m) * 60
            st.session_state[f"{k}_d"] = d
            st.session_state[f"{k}_m"] = m
            st.session_state[f"{k}_s"] = s
            st.session_state[k] = deg # Sync float
        else:
            st.session_state[k] = convert_single_val(rad_val, 'rad', u_out)
            
    st.session_state.fmt_in_box = st.session_state.fmt_out_box
    st.session_state.input_fmt = st.session_state.fmt_out_box
    st.session_state.fmt_out_box = '-- Seleziona --'
    st.toast(f"✅ Conversione {u_in} -> {u_out} completata!")

# --- DEFINIZIONE FUNZIONE DI RESET (Definita PRIMA della Sidebar) ---
def clear_solution_state():
    """Reset logico, preserva input."""
    st.session_state.step_index = 0
    st.session_state.master_plan = []
    st.session_state.quiz_options = None
    st.session_state.quiz_target_options = None
    st.session_state.engine_instance = None
    st.session_state.strategy_solved = False
    st.session_state.strategy_data = None
    st.session_state.chosen_diag_strategy = None
    st.session_state.current_quiz_options = None
    st.session_state.step_sub_state = 'ask_what'
    st.session_state.goals_met = False
    st.session_state.current_available_vars = set()

def full_reset():
    for k in keys_to_init:
        if k in ['interactive_mode', 'goals_met', 'strategy_solved', 'data_imported']: st.session_state[k] = False
        elif k in ['input_fmt', 'target_fmt', 'fmt_in_box', 'fmt_out_box']: st.session_state[k] = 'GON (Centesimali)'
        elif str(k).startswith('in_'): st.session_state[k] = 0.0
        elif k == 'user_targets': st.session_state[k] = []
        elif k in ['uploaded_df', 'last_feedback']: st.session_state[k] = None
        else: st.session_state[k] = 0.0
    clear_solution_state()

def make_compact_table(data_dict, keys, engine, exclude_keys=None, is_input_table=False):
    if exclude_keys is None: exclude_keys = []
    valid_keys = [k for k in keys if k in data_dict and k not in exclude_keys]
    if not valid_keys: return "<p>Nessun dato.</p>"
    headers = "".join([f"<th>{engine.text_labels.get(k,k)}</th>" for k in valid_keys])
    values = ""
    for k in valid_keys:
        val_str = engine.fmt(data_dict.get(k), k, latex=False, is_input=is_input_table)
        values += f"<td>{val_str}</td>"
    return f"<div class='compact-table-container'><table class='geo-table'><thead><tr>{headers}</tr></thead><tbody><tr>{values}</tr></tbody></table></div>"

def generate_method_distractors(valid_methods):
    methods_pool = [
        "Teorema del Coseno (LAL)", "Coseno Inverso (LLL)", "Teorema dei Seni",
        "180° - somma altri due angoli", "Somma di due angoli", "Sottrazione angolare",
        "Trigonometria (Area)", "Teorema di Pitagora", "Formula di Erone"
    ]
    # Rimuovi validi dal pool
    pool = [m for m in methods_pool if m not in valid_methods]
    distractors = random.sample(pool, min(3, len(pool)))
    # Includi TUTTI i validi
    options = list(set(distractors + valid_methods))
    random.shuffle(options)
    return options

def get_next_step_options(engine, current_step_idx, plan, available_keys_now):
    valid_options = []
    seen_keys = set()
    
    # 1. Cerca nel piano tutti i passaggi che possono essere eseguiti ORA
    for i in range(current_step_idx, len(plan)):
        step = plan[i]
        k = step['target_key']
        if k in seen_keys: continue
        
        needed = step.get('dependencies', [])
        if not needed or all(dep in available_keys_now for dep in needed):
            valid_options.append({'key': k, 'label': engine.get_name(k), 'plan_idx': i, 'valid': True})
            seen_keys.add(k)
            
    # 2. Se meno di 4 opzioni, aggiungi distrattori (elementi futuri o non calcolabili)
    if len(valid_options) < 4:
        distractors = []
        # A. Elementi nel piano ma non ancora calcolabili
        for i in range(current_step_idx, len(plan)):
            step = plan[i]
            k = step['target_key']
            if k not in seen_keys:
                distractors.append({'key': k, 'label': engine.get_name(k), 'plan_idx': i, 'valid': False})
                seen_keys.add(k)
        # B. Altri elementi geometrici non nel piano
        all_keys = list(engine.labels.keys())
        random.shuffle(all_keys)
        for k in all_keys:
            if k not in seen_keys and k not in available_keys_now:
                distractors.append({'key': k, 'label': engine.get_name(k), 'plan_idx': -1, 'valid': False})
                seen_keys.add(k)
        
        # Riempi fino a 4
        needed = 4 - len(valid_options)
        if len(distractors) > needed: random.shuffle(distractors)
        valid_options.extend(distractors[:needed])
            
    random.shuffle(valid_options)
    return valid_options

# --- ENGINE ---
class GeoSolverEngine:
    def __init__(self):
        self.dati = {}; self.unit = 'gon'; self.steps = []; self.input_snapshot = {}; self.area_mode = None; self.main_diagonal = None
        self.labels = {
            'a': ('a', 'Lato a (AB)'), 'b': ('b', 'Lato b (BC)'),
            'c': ('c', 'Lato c (CD)'), 'd': ('d', 'Lato d (DA)'),
            'e': ('e', 'Diag. e (AC)'), 'f': ('f', 'Diag. f (BD)'),
            'alpha': (r'\alpha', 'Angolo α (A)'), 'beta': (r'\beta', 'Angolo β (B)'),
            'gamma': (r'\gamma', 'Angolo γ (C)'), 'delta': (r'\delta', 'Angolo δ (D)'),
            'alpha1': (r'\alpha_1', 'Parz. α₁'), 'alpha2': (r'\alpha_2', 'Parz. α₂'),
            'beta1': (r'\beta_1', 'Parz. β₁'), 'beta2': (r'\beta_2', 'Parz. β₂'),
            'gamma1': (r'\gamma_1', 'Parz. γ₁'), 'gamma2': (r'\gamma_2', 'Parz. γ₂'),
            'delta1': (r'\delta_1', 'Parz. δ₁'), 'delta2': (r'\delta_2', 'Parz. δ₂'),
            'Perimetro': ('P', 'Perimetro'), 'Area': ('A', 'Area Totale'),
            'Area1': ('A_1', 'Area Triangolo 1'), 'Area2': ('A_2', 'Area Triangolo 2')
        }
        self.uni_labels = {
            'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ',
            'alpha1': 'α₁', 'alpha2': 'α₂', 'beta1': 'β₁', 'beta2': 'β₂',
            'gamma1': 'γ₁', 'gamma2': 'γ₂', 'delta1': 'δ₁', 'delta2': 'δ₂',
            'a': 'a', 'b': 'b', 'c': 'c', 'd': 'd', 'e': 'e', 'f': 'f',
            'Perimetro': 'P', 'Area': 'A', 'Area1': 'A₁', 'Area2': 'A₂'
        }
        self.text_labels = {k: v[1] for k, v in self.labels.items()}
        self.tri_defs = [
            {'name': 'ABC', 'sides': ['a','b','e'], 'angles': ['beta','gamma1','alpha1'], 'area': 'Area1'},
            {'name': 'ADC', 'sides': ['d','c','e'], 'angles': ['delta','gamma2','alpha2'], 'area': 'Area2'},
            {'name': 'ABD', 'sides': ['a','d','f'], 'angles': ['alpha','delta1','beta1'], 'area': 'Area1'},
            {'name': 'BCD', 'sides': ['b','c','f'], 'angles': ['gamma','delta2','beta2'], 'area': 'Area2'}
        ]

    def set_dati(self, data, unit):
        self.dati = data.copy(); self.input_snapshot = data.copy(); self.unit = unit; self.steps = []; self.area_mode = None; self.main_diagonal = None
        if 'e' in self.input_snapshot: self.main_diagonal = 'e'
        elif 'f' in self.input_snapshot: self.main_diagonal = 'f'

    def get_sym(self, k): return self.labels.get(k, (k,k))[0]
    def get_uni(self, k): return self.uni_labels.get(k, k)
    def get_name(self, k): return self.labels.get(k, (k,k))[1]

    def fmt(self, v, k, latex=False, precision=2, is_input=False, for_plot=False):
        if v is None: return "-"
        is_ang = any(x in k for x in ['alpha','beta','gamma','delta'])
        if is_ang:
            deg = np.degrees(v)
            if for_plot: return f"{v*(200/np.pi):g}g" if self.unit=='gon' else f"{deg:g}°"
            if self.unit == 'dms': return decimal_to_dms_str(deg) if latex else decimal_to_dms_str(deg).replace(r'^\circ', '°')
            if self.unit == 'gon': return f"{v*(200/np.pi):g} gon"
            if self.unit == 'rad': return f"{v:g} rad"
            return f"{deg:g}{r'^\circ' if latex else '°'}"
        return f"{v:g}" if is_input else f"{v:.{precision}f}"

    def log_step(self, k, method, desc, lit, num, res, valid_methods=None, alternatives=None, deps=None):
        self.dati[k] = res
        if valid_methods is None: valid_methods = [method]
        if alternatives is None: alternatives = {}
        if method not in alternatives:
            alternatives[method] = {'lit': lit, 'num': f"{num} = \mathbf{{{self.fmt(res, k, True, 4)}}}", 'deps': deps or []}
        
        self.steps.append({
            'titolo': f"Calcolo {self.get_name(k)}", 'target_key': k, 'method': method,
            'valid_methods': valid_methods, 'alternatives': alternatives, 'desc': desc,
            'latex_lit': lit, 'latex_num': f"{num} = \mathbf{{{self.fmt(res, k, True, 4)}}}",
            'dependencies': deps or []
        })

    def check_angle_sum_possibility(self, t_def, target_angle):
        others = [a for a in t_def['angles'] if a != target_angle]
        return all(ang in self.dati for ang in others)

    def _inject_180_option(self, ang, val, t_def, alts, methods):
        if self.check_angle_sum_possibility(t_def, ang):
            method_name = "180° - somma altri due angoli"
            if method_name not in methods: methods.append(method_name)
            
            others = [a for a in t_def['angles'] if a != ang]
            tot_str = "180^\circ" if self.unit != 'gon' else "200^g"
            lit = fr"{self.get_sym(ang)} = {tot_str} - ({self.get_sym(others[0])} + {self.get_sym(others[1])})"
            num = fr"{tot_str} - ({self.fmt(self.dati[others[0]],others[0],True,is_input=True)} + {self.fmt(self.dati[others[1]],others[1],True,is_input=True)})"
            alts[method_name] = {'lit': lit, 'num': f"{num} = \mathbf{{{self.fmt(val, ang, True, 4)}}}", 'deps': others}
        return alts, methods

    def check_sine_possibility(self, t_def, target_angle):
        sides = t_def['sides']; angles = t_def['angles']
        target_idx = angles.index(target_angle)
        opp_side = sides[(target_idx - 1) % 3] # Lato opposto corretto
        if opp_side not in self.dati: return None
        for i in range(3):
            if i == target_idx: continue
            # Cerca una coppia nota (Angolo, Lato Opposto)
            if angles[i] in self.dati and sides[(i - 1) % 3] in self.dati: 
                return (sides[(i - 1) % 3], angles[i])
        return None

    def check_SSS_possibility(self, t_def, target_angle):
        s = t_def['sides']
        return all(side in self.dati for side in s)

    # --- SOLVERS ---
    def solve_SAS_direct(self, s1, s2, ang, s3, t_name):
        if s3 in self.dati: return False
        if not all(k in self.dati for k in [s1, s2, ang]): return False
        v1, v2, va = self.dati[s1], self.dati[s2], self.dati[ang]
        res = np.sqrt(v1**2 + v2**2 - 2*v1*v2*np.cos(va))
        lit = fr"{self.get_sym(s3)} = \sqrt{{{self.get_sym(s1)}^2 + {self.get_sym(s2)}^2 - 2 \cdot {self.get_sym(s1)} \cdot {self.get_sym(s2)} \cdot \cos({self.get_sym(ang)})}}"
        num = fr"\sqrt{{{self.fmt(v1,s1,is_input=True)}^2 + {self.fmt(v2,s2,is_input=True)}^2 - 2 \cdot {self.fmt(v1,s1,is_input=True)} \cdot {self.fmt(v2,s2,is_input=True)} \cdot \cos({self.fmt(va,ang,True,is_input=True)})}}"
        self.log_step(s3, "Teorema del Coseno (LAL)", f"Triangolo {t_name}: noti {self.get_uni(s1)}, {self.get_uni(s2)} e {self.get_uni(ang)}.", lit, num, res, deps=[s1, s2, ang])
        if (s3 == 'e' or s3 == 'f') and self.main_diagonal is None:
            self.main_diagonal = s3
        return True

    def solve_SSS_direct(self, s1, s2, s3_opp, ang, t_def):
        if ang in self.dati: return False
        # Priorità Didattica: Se conosciamo già 2 angoli, usiamo la Somma Interna (180°) invece di SSS
        known_angles = [k for k in t_def['angles'] if k in self.dati]
        if len(known_angles) >= 2: return False

        if not all(k in self.dati for k in [s1, s2, s3_opp]): return False
        v1, v2, v3 = self.dati[s1], self.dati[s2], self.dati[s3_opp]
        val = (v1**2 + v2**2 - v3**2)/(2*v1*v2)
        res = np.arccos(np.clip(val, -1, 1))
        
        # Default Logic
        methods = ["Coseno Inverso (LLL)"]
        alts = {}
        lit_cos = fr"{self.get_sym(ang)} = \arccos\left( \frac{{{self.get_sym(s1)}^2 + {self.get_sym(s2)}^2 - {self.get_sym(s3_opp)}^2}}{{2 * {self.get_sym(s1)} * {self.get_sym(s2)}}} \right)"
        num_cos = fr"\arccos\left( \frac{{{self.fmt(v1,s1,is_input=True)}^2 + {self.fmt(v2,s2,is_input=True)}^2 - {self.fmt(v3,s3_opp,is_input=True)}^2}}{{2 * {self.fmt(v1,s1,is_input=True)} * {self.fmt(v2,s2,is_input=True)}}} \right)"
        num_cos_full = f"{num_cos} = \mathbf{{{self.fmt(res, ang, True, 4)}}}"
        alts["Coseno Inverso (LLL)"] = {'lit': lit_cos, 'num': num_cos_full, 'deps': [s1, s2, s3_opp]}

        alts, methods = self._generate_angle_alternatives(ang, res, t_def, "Coseno Inverso (LLL)", alts, methods)
        
        main_method = "Coseno Inverso (LLL)"
        deps = [s1, s2, s3_opp]

        lit_final = alts[main_method]['lit']
        num_final_raw = alts[main_method]['num'].split(' = ')[0] # Hack for log_step

        self.log_step(ang, main_method, f"Triangolo {t_def['name']}: noti i 3 lati.", lit_final, num_final_raw, res, valid_methods=methods, alternatives=alts, deps=deps)
        return True

    def solve_Sine_Side(self, s_known, a_known, a_target_opp, s_target, t_name):
        if s_target in self.dati: return False
        if all(k in self.dati for k in [s_known, a_known, a_target_opp]):
            res = self.dati[s_known] * np.sin(self.dati[a_target_opp]) / np.sin(self.dati[a_known])
            
            lit = fr"{self.get_sym(s_target)} = {self.get_sym(s_known)} \cdot \frac{{\sin({self.get_sym(a_target_opp)})}}{{\sin({self.get_sym(a_known)})}}"
            num = fr"{self.fmt(self.dati[s_known], s_known, is_input=True)} \cdot \frac{{\sin({self.fmt(self.dati[a_target_opp], a_target_opp, True, is_input=True)})}}{{\sin({self.fmt(self.dati[a_known], a_known, True, is_input=True)})}}"
            
            self.log_step(s_target, "Teorema dei Seni", f"Triangolo {t_name}: noti un lato e due angoli.", lit, num, res, deps=[s_known, a_known, a_target_opp])
            if (s_target == 'e' or s_target == 'f') and self.main_diagonal is None:
                self.main_diagonal = s_target
            return True
        return False

    def solve_Sine_Angle(self, s_known, a_known, s_target_opp, a_target, t_name):
        if a_target in self.dati: return False
        if all(k in self.dati for k in [s_known, a_known, s_target_opp]):
            val_sin = (self.dati[s_target_opp] * np.sin(self.dati[a_known])) / self.dati[s_known]
            if abs(val_sin) > 1: return False
            res = np.arcsin(val_sin)
            lit = fr"\sin({self.get_sym(a_target)}) = \frac{{{self.get_sym(s_target_opp)} \cdot \sin({self.get_sym(a_known)})}}{{{self.get_sym(s_known)}}}"
            num = fr"\frac{{{self.fmt(self.dati[s_target_opp], s_target_opp, is_input=True)} \cdot \sin({self.fmt(self.dati[a_known], a_known, True, is_input=True)})}}{{{self.fmt(self.dati[s_known], s_known, is_input=True)}}}"
            self.log_step(a_target, "Teorema dei Seni", f"Triangolo {t_name}: noti due lati e un angolo opposto.", lit, num, res, deps=[s_known, a_known, s_target_opp])
            return True
        return False

    def solve_Tri_Sum(self, a1, a2, a3, t_def):
        if a3 in self.dati: return False
        if a1 in self.dati and a2 in self.dati:
            tot = np.pi
            res = tot - (self.dati[a1] + self.dati[a2])
            tot_str = "180^\circ" if self.unit != 'gon' else "200^g"
            lit = fr"{self.get_sym(a3)} = {tot_str} - ({self.get_sym(a1)} + {self.get_sym(a2)})"
            num = fr"{tot_str} - ({self.fmt(self.dati[a1],a1,True,is_input=True)} + {self.fmt(self.dati[a2],a2,True,is_input=True)})"
            num_full = f"{num} = \mathbf{{{self.fmt(res, a3, True, 4)}}}"
            
            methods = ["180° - somma altri due angoli"]
            alts = {}
            alts["180° - somma altri due angoli"] = {'lit': lit, 'num': num_full, 'deps': [a1, a2]}
            
            alts, methods = self._generate_angle_alternatives(a3, res, t_def, "180° - somma altri due angoli", alts, methods)
            
            self.log_step(a3, "180° - somma altri due angoli", f"Triangolo {t_def['name']}.", lit, num, res, valid_methods=methods, alternatives=alts, deps=[a1, a2])
            return True
        return False

    def solve_Sum(self, tot, p1, p2):
        target = None
        res = 0.0
        method = ""
        desc = ""
        lit = ""
        num = ""
        deps = []

        if tot not in self.dati and p1 in self.dati and p2 in self.dati:
            target = tot
            res = self.dati[p1] + self.dati[p2]
            method = "Somma di due angoli"
            desc = f"Somma {self.get_uni(p1)} + {self.get_uni(p2)}."
            lit = fr"{self.get_sym(tot)} = {self.get_sym(p1)} + {self.get_sym(p2)}"
            num = fr"{self.fmt(self.dati[p1],p1,True,is_input=True)} + {self.fmt(self.dati[p2],p2,True,is_input=True)}"
            deps = [p1, p2]
        elif p1 not in self.dati and tot in self.dati and p2 in self.dati:
            target = p1
            res = self.dati[tot] - self.dati[p2]
            method = "Sottrazione angolare"
            desc = f"Sottrazione {self.get_uni(tot)} - {self.get_uni(p2)}."
            lit = fr"{self.get_sym(p1)} = {self.get_sym(tot)} - {self.get_sym(p2)}"
            num = fr"{self.fmt(self.dati[tot],tot,True,is_input=True)} - {self.fmt(self.dati[p2],p2,True,is_input=True)}"
            deps = [tot, p2]
        
        if target:
            methods = [method]
            alts = {method: {'lit': lit, 'num': f"{num} = \mathbf{{{self.fmt(res, target, True, 4)}}}", 'deps': deps}}
            
            # Check Alternatives (180, Sines, etc.)
            for t in self.tri_defs:
                if target in t['angles']:
                    # 1. Sum 180
                    if self.check_angle_sum_possibility(t, target):
                        m_alt = "180° - somma altri due angoli"
                        if m_alt not in methods: methods.append(m_alt)
                        others = [a for a in t['angles'] if a != target]
                        tot_str = "180^\circ" if self.unit != 'gon' else "200^g"
                        l_alt = fr"{self.get_sym(target)} = {tot_str} - ({self.get_sym(others[0])} + {self.get_sym(others[1])})"
                        n_alt = fr"{tot_str} - ({self.fmt(self.dati[others[0]],others[0],True,is_input=True)} + {self.fmt(self.dati[others[1]],others[1],True,is_input=True)})"
                        alts[m_alt] = {'lit': l_alt, 'num': f"{n_alt} = \mathbf{{{self.fmt(res, target, True, 4)}}}", 'deps': others}
                    
                    # 2. Sines
                    pair = self.check_sine_possibility(t, target)
                    if pair:
                        m_sin = "Teorema dei Seni"
                        if m_sin not in methods: methods.append(m_sin)
                        s_known, a_known = pair
                        a_idx = t['angles'].index(target); s_opp = t['sides'][a_idx]
                        l_sin = fr"{self.get_sym(target)} = \arcsin\left( \frac{{{self.get_sym(s_opp)} \cdot \sin({self.get_sym(a_known)})}}{{{self.get_sym(s_known)}}} \right)"
                        n_sin = fr"\arcsin\left( \frac{{{self.fmt(self.dati[s_opp],s_opp,is_input=True)} \cdot \sin({self.fmt(self.dati[a_known],a_known,True,is_input=True)})}}{{{self.fmt(self.dati[s_known],s_known,is_input=True)}}} \right)"
                        alts[m_sin] = {'lit': l_sin, 'num': f"{n_sin} = \mathbf{{{self.fmt(res, target, True, 4)}}}", 'deps': [s_known, a_known, s_opp]}
            
            self.log_step(target, method, desc, lit, num, res, valid_methods=methods, alternatives=alts, deps=deps)
            return True
        return False

    def solve_Area_Triangle(self, t_def):
        area_key = t_def['area']
        t_name = t_def['name']
        
        # Consistency check: usa sempre la stessa diagonale per le aree
        current_mode = 'e' if t_name in ['ABC', 'ADC'] else 'f'
        if self.area_mode is not None and self.area_mode != current_mode: return False
        
        valid_perms = []
        if t_name == 'ABC': perms = [('a','b','beta'), ('b','e','gamma1'), ('a','e','alpha1')]
        elif t_name == 'ADC': perms = [('c','d','delta'), ('c','e','gamma2'), ('d','e','alpha2')]
        elif t_name == 'ABD': perms = [('a','d','alpha'), ('d','f','delta1'), ('a','f','beta1')]
        elif t_name == 'BCD': perms = [('b','c','gamma'), ('c','f','delta2'), ('b','f','beta2')]
        else: perms = []

        for p in perms:
            if all(k in self.dati for k in p): valid_perms.append(p)
        
        if not valid_perms or any(s['target_key'] == area_key for s in self.steps): return False

        if self.area_mode is None: self.area_mode = current_mode

        s1, s2, ang = valid_perms[0]
        val = 0.5 * self.dati[s1] * self.dati[s2] * np.sin(self.dati[ang])
        
        methods = []; alts = {}
        for (s1k, s2k, angk) in valid_perms:
            mn = f"Trigonometria ({self.get_uni(s1k)}, {self.get_uni(s2k)}, {self.get_uni(angk)})"
            methods.append(mn)
            lit = fr"{self.get_sym(area_key)} = \frac{{1}}{{2}} \cdot {self.get_sym(s1k)} \cdot {self.get_sym(s2k)} \cdot \sin({self.get_sym(angk)})"
            num = fr"\frac{{1}}{{2}} \cdot {self.fmt(self.dati[s1k],s1k,is_input=True)} \cdot {self.fmt(self.dati[s2k],s2k,is_input=True)} \cdot \sin({self.fmt(self.dati[angk],angk,True,is_input=True)})"
            alts[mn] = {'lit': lit, 'num': f"{num} = \mathbf{{{self.fmt(val, area_key, True, 4)}}}", 'deps': [s1k, s2k, angk]}

        self.log_step(area_key, methods[0], f"Area {t_name}", alts[methods[0]]['lit'], alts[methods[0]]['num'].split(' = ')[0], val, valid_methods=methods, alternatives=alts, deps=[s1, s2, ang])
        return True

    def _generate_angle_alternatives(self, ang, val, t_def, current_method_name, alternatives_dict, valid_methods_list):
        final_res_str = self.fmt(val, ang, True, 4)
        
        if self.check_angle_sum_possibility(t_def, ang):
            others = [a for a in t_def['angles'] if a != ang]
            tot_str = "180^\circ" if self.unit != 'gon' else "200^g"
            lit = fr"{self.get_sym(ang)} = {tot_str} - ({self.get_sym(others[0])} + {self.get_sym(others[1])})"
            num = fr"{tot_str} - ({self.fmt(self.dati[others[0]],others[0],True,is_input=True)} + {self.fmt(self.dati[others[1]],others[1],True,is_input=True)})"
            full = f"{num} = \mathbf{{{final_res_str}}}"
            
            if "180° - somma altri due angoli" not in valid_methods_list:
                valid_methods_list.append("180° - somma altri due angoli")
            alternatives_dict["180° - somma altri due angoli"] = {'lit': lit, 'num': full, 'deps': others}

        if self.check_SSS_possibility(t_def, ang):
            s = t_def['sides']; a_idx = t_def['angles'].index(ang)
            s3_opp = s[(a_idx - 1) % 3]; s1 = s[a_idx]; s2 = s[(a_idx + 1) % 3]
            lit = fr"{self.get_sym(ang)} = \arccos\left( \frac{{{self.get_sym(s1)}^2 + {self.get_sym(s2)}^2 - {self.get_sym(s3_opp)}^2}}{{2 \cdot {self.get_sym(s1)} \cdot {self.get_sym(s2)}}} \right)"
            num = fr"\arccos\left( \frac{{{self.fmt(self.dati[s1],s1,is_input=True)}^2 + {self.fmt(self.dati[s2],s2,is_input=True)}^2 - {self.fmt(self.dati[s3_opp],s3_opp,is_input=True)}^2}}{{2 \cdot {self.fmt(self.dati[s1],s1,is_input=True)} \cdot {self.fmt(self.dati[s2],s2,is_input=True)}}} \right)"
            full = f"{num} = \mathbf{{{final_res_str}}}"
            if "Coseno Inverso (LLL)" not in valid_methods_list:
                valid_methods_list.append("Coseno Inverso (LLL)")
            alternatives_dict["Coseno Inverso (LLL)"] = {'lit': lit, 'num': full, 'deps': [s1, s2, s3_opp]}

        pair = self.check_sine_possibility(t_def, ang)
        if pair:
            s_known, a_known = pair
            a_idx = t_def['angles'].index(ang); s_opp = t_def['sides'][(a_idx - 1) % 3]
            lit = fr"{self.get_sym(ang)} = \arcsin\left( \frac{{{self.get_sym(s_opp)} \cdot \sin({self.get_sym(a_known)})}}{{{self.get_sym(s_known)}}} \right)"
            num = fr"\arcsin\left( \frac{{{self.fmt(self.dati[s_opp],s_opp,is_input=True)} \cdot \sin({self.fmt(self.dati[a_known],a_known,True,is_input=True)})}}{{{self.fmt(self.dati[s_known],s_known,is_input=True)}}} \right)"
            full = f"{num} = \mathbf{{{final_res_str}}}"
            if "Teorema dei Seni" not in valid_methods_list:
                valid_methods_list.append("Teorema dei Seni")
            alternatives_dict["Teorema dei Seni"] = {'lit': lit, 'num': full, 'deps': [s_known, a_known, s_opp]}
            
        return alternatives_dict, valid_methods_list

    def _generate_side_alternatives(self, side, val, t_def, current_method_name, alternatives_dict, valid_methods_list):
        final_res_str = self.fmt(val, side, True, 4)
        
        # Mapping: Il lato all'indice j è opposto all'angolo all'indice (j+1)%3
        s_idx = t_def['sides'].index(side)
        ang_opp_name = t_def['angles'][(s_idx + 1) % 3]
        
        # 1. Teorema del Coseno (LAL)
        s_other1 = t_def['sides'][(s_idx + 1) % 3]
        s_other2 = t_def['sides'][(s_idx + 2) % 3]
        
        if all(k in self.dati for k in [s_other1, s_other2, ang_opp_name]):
            lit = fr"{self.get_sym(side)} = \sqrt{{{self.get_sym(s_other1)}^2 + {self.get_sym(s_other2)}^2 - 2 \cdot {self.get_sym(s_other1)} \cdot {self.get_sym(s_other2)} \cdot \cos({self.get_sym(ang_opp_name)})}}"
            num = fr"\sqrt{{{self.fmt(self.dati[s_other1],s_other1,is_input=True)}^2 + {self.fmt(self.dati[s_other2],s_other2,is_input=True)}^2 - 2 \cdot {self.fmt(self.dati[s_other1],s_other1,is_input=True)} \cdot {self.fmt(self.dati[s_other2],s_other2,is_input=True)} \cdot \cos({self.fmt(self.dati[ang_opp_name],ang_opp_name,True,is_input=True)})}}"
            full = f"{num} = \mathbf{{{final_res_str}}}"
            
            if "Teorema del Coseno (LAL)" not in valid_methods_list:
                valid_methods_list.append("Teorema del Coseno (LAL)")
            alternatives_dict["Teorema del Coseno (LAL)"] = {'lit': lit, 'num': full, 'deps': [s_other1, s_other2, ang_opp_name]}

        # 2. Teorema dei Seni
        if ang_opp_name in self.dati:
            for i in range(3):
                if t_def['sides'][i] == side: continue
                s_k = t_def['sides'][i]
                a_k = t_def['angles'][(i + 1) % 3]
                if s_k in self.dati and a_k in self.dati:
                    lit = fr"{self.get_sym(side)} = {self.get_sym(s_k)} \cdot \frac{{\sin({self.get_sym(ang_opp_name)})}}{{\sin({self.get_sym(a_k)})}}"
                    num = fr"{self.fmt(self.dati[s_k], s_k, is_input=True)} \cdot \frac{{\sin({self.fmt(self.dati[ang_opp_name], ang_opp_name, True, is_input=True)})}}{{\sin({self.fmt(self.dati[a_k], a_k, True, is_input=True)})}}"
                    full = f"{num} = \mathbf{{{final_res_str}}}"
                    
                    if "Teorema dei Seni" not in valid_methods_list:
                        valid_methods_list.append("Teorema dei Seni")
                    alternatives_dict["Teorema dei Seni"] = {'lit': lit, 'num': full, 'deps': [s_k, a_k, ang_opp_name]}
                    break 

        return alternatives_dict, valid_methods_list

    def generate_step_description(self, target_key, available_keys):
        relevant_triangles = []
        
        candidates = self.tri_defs
        if self.main_diagonal == 'e':
            candidates = [t for t in self.tri_defs if t['name'] in ['ABC', 'ADC']]
        elif self.main_diagonal == 'f':
            candidates = [t for t in self.tri_defs if t['name'] in ['ABD', 'BCD']]
            
        for t in candidates:
            if target_key in t['sides'] or target_key in t['angles']:
                relevant_triangles.append(t)
        
        if relevant_triangles:
            descs = []
            for t in relevant_triangles:
                k_sides_idx = [i for i, s in enumerate(t['sides']) if s in available_keys]
                k_angles_idx = [i for i, a in enumerate(t['angles']) if a in available_keys]
                
                ns = len(k_sides_idx)
                na = len(k_angles_idx)
                
                txt = ""
                if ns == 3:
                    txt = "noti i 3 lati (LLL)"
                elif ns == 2 and na >= 1:
                    # Check SAS (LAL) - Angolo compreso
                    is_sas = False
                    for a_i in k_angles_idx:
                        if ((a_i + 1) % 3) in k_sides_idx and ((a_i + 2) % 3) in k_sides_idx:
                            is_sas = True; break
                    txt = "noti 2 lati e l'angolo compreso (LAL)" if is_sas else "noti 2 lati e un angolo opposto (LLA)"
                elif ns == 1 and na >= 2:
                    # Check ASA (ALA) - Lato compreso
                    is_asa = False
                    for s_i in k_sides_idx:
                        if ((s_i + 1) % 3) in k_angles_idx and ((s_i + 2) % 3) in k_angles_idx:
                            is_asa = True; break
                    txt = "noti un lato e i 2 angoli adiacenti (ALA)" if is_asa else "noti un lato e 2 angoli (AAL)"
                elif ns + na > 0:
                     s_lbl = "lato" if ns == 1 else "lati"
                     a_lbl = "angolo" if na == 1 else "angoli"
                     if ns > 0 and na > 0: txt = f"noti {ns} {s_lbl} e {na} {a_lbl}"
                     elif ns > 0: txt = f"noti {ns} {s_lbl}"
                     elif na > 0: txt = f"noti {na} {a_lbl}"
                
                if txt: descs.append(f"Triangolo {t['name']}: {txt}.")
            
            if descs: return " ".join(descs)
        return None

    def solve(self):
        # Usa sempre il risolutore generale iterativo per garantire che tutte le strade
        # vengano esplorate nell'ordine di priorità corretto (180° > Differenze)
        self.solve_general()
        self.finalize_results()

    def solve_general(self):
        for _ in range(10):
            change = False

            triangles_to_solve = self.tri_defs
            if self.main_diagonal:
                if self.main_diagonal == 'e':
                    triangles_to_solve = [t for t in self.tri_defs if t['name'] in ['ABC', 'ADC']]
                elif self.main_diagonal == 'f':
                    triangles_to_solve = [t for t in self.tri_defs if t['name'] in ['ABD', 'BCD']]

            for t in triangles_to_solve:
                a = t['angles']; s = t['sides']
                
                # 1. Somma Interna (Priorità Massima)
                if self.solve_Tri_Sum(a[0], a[1], a[2], t): change=True; continue
                if self.solve_Tri_Sum(a[1], a[2], a[0], t): change=True; continue
                if self.solve_Tri_Sum(a[2], a[0], a[1], t): change=True; continue
                
                # 2. Teoremi Lati/Angoli
                for s1, s2, ang, s3 in [(s[0],s[1],a[0],s[2]), (s[1],s[2],a[1],s[0]), (s[2],s[0],a[2],s[1])]:
                    if self.solve_SAS_direct(s1, s2, ang, s3, t['name']): change = True
                for s1, s2, s3, ang in [(s[0],s[1],s[2],a[0]), (s[1],s[2],s[0],a[1]), (s[2],s[0],s[1],a[2])]:
                    if self.solve_SSS_direct(s1, s2, s3, ang, t): change = True
                
                # 3. Teorema dei Seni (Lati e Angoli)
                pairs = [(s[2], a[0]), (s[0], a[1]), (s[1], a[2])]
                for i in range(3):
                    s_k, a_k = pairs[i]
                    if s_k in self.dati and a_k in self.dati:
                        for j in range(3):
                            if i == j: continue
                            s_t, a_t = pairs[j]
                            if self.solve_Sine_Side(s_k, a_k, a_t, s_t, t['name']): change = True
                            if self.solve_Sine_Angle(s_k, a_k, s_t, a_t, t['name']): change = True

                self.solve_Area_Triangle(t)

            # Somme/Differenze Angolari (Vertici) - Eseguite dopo i triangoli
            for tot, p1, p2 in [('alpha','alpha1','alpha2'), ('gamma','gamma1','gamma2'), ('beta','beta1','beta2'), ('delta','delta1','delta2')]:
                if self.solve_Sum(tot, p1, p2): change = True
                if self.solve_Sum(tot, p2, p1): change = True 
            
            if not change: break

    def finalize_results(self):
        d = self.dati
        if 'Area1' in d and 'Area2' in d and 'Area' not in d:
            Atot = d['Area1'] + d['Area2']
            lit = "A_{tot} = A_1 + A_2"
            num = f"{self.fmt(d['Area1'],'Area1',is_input=True)} + {self.fmt(d['Area2'],'Area2',is_input=True)}"
            full_num = f"{num} = \mathbf{{{self.fmt(Atot, 'Area', True, 4)}}}"
            
            method_name = "Somma Aree Parziali"
            alts = {method_name: {'lit': lit, 'num': full_num, 'deps': ['Area1', 'Area2']}}
            
            self.steps.append({
                'titolo': "Calcolo Area Totale", 'target_key': 'Area',
                'method': method_name, 'valid_methods': [method_name], 'alternatives': alts,
                'desc': "Somma delle aree dei due triangoli.",
                'latex_lit': lit, 'latex_num': full_num,
                'dependencies': ['Area1', 'Area2']
            })
            self.dati['Area'] = Atot

        if all(k in d for k in 'abcd') and 'Perimetro' not in d:
            P = sum(d[k] for k in 'abcd')
            lit = "P = a + b + c + d"
            num = f"{self.fmt(d['a'],'a',is_input=True)} + {self.fmt(d['b'],'b',is_input=True)} + {self.fmt(d['c'],'c',is_input=True)} + {self.fmt(d['d'],'d',is_input=True)}"
            full_num = f"{num} = \mathbf{{{self.fmt(P, 'Perimetro', True, 4)}}}"
            
            method_name = "Somma Lati Esterni"
            alts = {method_name: {'lit': lit, 'num': full_num, 'deps': ['a','b','c','d']}}
            
            self.steps.append({
                'titolo': "Calcolo Perimetro", 'target_key': 'Perimetro',
                'method': method_name, 'valid_methods': [method_name], 'alternatives': alts,
                'desc': "Somma dei quattro lati esterni.",
                'latex_lit': lit, 'latex_num': full_num,
                'dependencies': ['a','b','c','d']
            })
            self.dati['Perimetro'] = P

    def get_strategy_hint(self):
        d = self.input_snapshot
        options = []

        # Opzioni Triangoli (4 possibili)
        can_ABC = 'a' in d and 'b' in d and 'beta' in d
        options.append({ 'label': "Risolvo il Triangolo ABC (traccio AC)", 'diag': 'e', 'valid': can_ABC, 'msg': "Ottimo! Hai i lati 'a', 'b' e l'angolo compreso 'beta'. È un caso LAL perfetto." if can_ABC else "Mancano dati per ABC." })
        
        can_ADC = 'c' in d and 'd' in d and 'delta' in d
        options.append({ 'label': "Risolvo il Triangolo ADC (traccio AC)", 'diag': 'e', 'valid': can_ADC, 'msg': "Corretto! Hai 'c', 'd' e 'delta'." if can_ADC else "Non hai abbastanza elementi per ADC." })
        
        can_ABD = 'a' in d and 'd' in d and 'alpha' in d
        options.append({ 'label': "Risolvo il Triangolo ABD (traccio BD)", 'diag': 'f', 'valid': can_ABD, 'msg': "Esatto! Con 'a', 'd' e 'alpha' puoi calcolare la diagonale BD." if can_ABD else "Non conosci i lati/angoli per ABD." })
        
        can_BCD = 'b' in d and 'c' in d and 'gamma' in d
        options.append({ 'label': "Risolvo il Triangolo BCD (traccio BD)", 'diag': 'f', 'valid': can_BCD, 'msg': "Bene! Hai 'b', 'c' e 'gamma'." if can_BCD else "Dati insufficienti per BCD." })

        return options if any(o['valid'] for o in options) else None

# --- FUNZIONE PLOT ---
def render_geometry_figure(engine, view_mode='input_only', step_idx_limit=None, plan=None):
    d = engine.dati
    inputs = engine.input_snapshot
    visible_keys = set(inputs.keys())
    if step_idx_limit is not None and plan is not None:
        for i in range(min(step_idx_limit, len(plan))):
            visible_keys.add(plan[i]['target_key'])
            
    # --- FILTERING BASED ON MAIN DIAGONAL ---
    md = engine.main_diagonal
    if md == 'e':
        if 'f' not in inputs: visible_keys.discard('f')
        for k in ['beta1','beta2','delta1','delta2']:
            if k not in inputs: visible_keys.discard(k)
    elif md == 'f':
        if 'e' not in inputs: visible_keys.discard('e')
        for k in ['alpha1','alpha2','gamma1','gamma2']:
            if k not in inputs: visible_keys.discard(k)
            
    if not all(k in d for k in ['a','b','beta']):
        st.warning("Impossibile disegnare la figura: mancano dati fondamentali per la base (lato a, lato b, angolo beta).")
        return

    Ax, Ay = 0, 0
    Bx, By = d['a'], 0
    Cx = Bx + d['b'] * np.cos(np.pi - d['beta']) # The old code was d['d'] which I am assuming is wrong
    Cy = By + d['b'] * np.sin(np.pi - d['beta']) # The old code was d['d'] which I am assuming is wrong
    Dx, Dy = None, None
    has_D = False
    
    if 'd' in d and 'alpha' in d:
        Dx = Ax + d['d'] * np.cos(d['alpha'])
        Dy = Ay + d['d'] * np.sin(d['alpha'])
        has_D = True
    elif not has_D and 'c' in d and 'gamma2' in d: 
         ang_AC = np.arctan2(Cy-Ay, Cx-Ax)
         Dx = Cx + d['c'] * np.cos(ang_AC + d['gamma2'])
         Dy = Cy + d['c'] * np.sin(ang_AC + d['gamma2'])
         has_D = True
    
    points = [[Ax,Ay], [Bx,By], [Cx,Cy]]
    if has_D: points.append([Dx,Dy])
    pts_arr = np.array(points)
    Gx = np.mean(pts_arr[:,0])
    Gy = np.mean(pts_arr[:,1])

    fig, ax = plt.subplots(figsize=(12, 8))
    bg_col = '#f5f5f5'
    poly1_pts = []
    poly2_pts = []
    
    has_e_vis = 'e' in d
    has_f_vis = 'f' in d 
    is_A1_solved = 'Area1' in visible_keys
    is_A2_solved = 'Area2' in visible_keys
    
    if has_e_vis: 
        poly1_pts = np.array([[Ax,Ay], [Bx,By], [Cx,Cy]])
        poly2_pts = np.array([[Ax,Ay], [Dx,Dy], [Cx,Cy]]) if has_D else []
    elif has_f_vis:
        poly1_pts = np.array([[Ax,Ay], [Bx,By], [Dx,Dy]]) if has_D else []
        poly2_pts = np.array([[Bx,By], [Cx,Cy], [Dx,Dy]]) if has_D else []
        
    if len(poly1_pts) > 0:
        col1 = '#c8e6c9' if is_A1_solved else bg_col
        ax.add_patch(Polygon(poly1_pts, closed=True, fc=col1, ec='none', lw=1, zorder=1))
    if len(poly2_pts) > 0:
        col2 = '#c8e6c9' if is_A2_solved else bg_col
        ax.add_patch(Polygon(poly2_pts, closed=True, fc=col2, ec='none', lw=1, zorder=1))

    def draw_side_custom(p1, p2, key_side):
        if key_side not in visible_keys:
            color = '#eeeeee'
            ls = '-'
            lw = 1
            lbl_text = ""
        else:
            is_input = key_side in inputs
            color = 'black' if is_input else 'red'
            ls = '-'
            lw = 1.5 if is_input else 2.5
            lbl_text = f"{key_side}={engine.fmt(d[key_side], key_side, for_plot=True)}"

        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, linestyle=ls, linewidth=lw, zorder=2)
        if lbl_text:
            mid = ((p1[0]+p2[0])/2, (p1[1]+p2[1])/2)
            ang_lbl = np.degrees(np.arctan2(p2[1]-p1[1], p2[0]-p1[0]))
            if 90 < ang_lbl <= 270 or -270 <= ang_lbl < -90: ang_lbl += 180
            ax.text(mid[0], mid[1], lbl_text, ha='center', va='center', rotation=ang_lbl, fontsize=9, color=color, fontweight='bold', bbox=dict(facecolor='white', alpha=0.9, edgecolor='none', pad=0.2), zorder=5)

    draw_side_custom((Ax,Ay), (Bx,By), 'a')
    draw_side_custom((Bx,By), (Cx,Cy), 'b')
    if has_D:
        draw_side_custom((Cx,Cy), (Dx,Dy), 'c')
        draw_side_custom((Dx,Dy), (Ax,Ay), 'd')

    show_red_diag = st.session_state.get('strategy_solved', False) and st.session_state.interactive_mode
    selected_diag = st.session_state.get('chosen_diag_strategy', None)

    # 1. Diagonale AC (e)
    should_show_e = 'e' in visible_keys
    force_show_e_strat = show_red_diag and selected_diag == 'e'
    
    if should_show_e or force_show_e_strat:
        if 'e' in inputs: d_col, d_ls, d_lw = 'black', '-', 1.5
        elif should_show_e and 'e' not in inputs: d_col, d_ls, d_lw = 'red', '-', 2.5
        else: d_col, d_ls, d_lw = 'blue', '--', 1.5
        
        ax.plot([Ax, Cx], [Ay, Cy], color=d_col, linestyle=d_ls, linewidth=d_lw, alpha=0.8, zorder=4)
        mid = ((Ax+Cx)/2, (Ay+Cy)/2)
        ang_lbl_e = np.degrees(np.arctan2(Cy - Ay, Cx - Ax))
        if 90 < ang_lbl_e <= 270 or -270 <= ang_lbl_e < -90: ang_lbl_e += 180
        lbl_e = f"e={engine.fmt(d['e'],'e',for_plot=True)}" if should_show_e else "e (AC)"
        ax.text(mid[0], mid[1], lbl_e, ha='center', va='center', rotation=ang_lbl_e, color=d_col, fontsize=9, fontweight='bold', bbox=dict(facecolor='white', alpha=0.9, edgecolor='none', pad=0.2), zorder=5)

    # 2. Diagonale BD (f)
    should_show_f = 'f' in visible_keys
    force_show_f_strat = show_red_diag and selected_diag == 'f'
    
    if should_show_f or force_show_f_strat:
        if 'f' in inputs: d_col, d_ls, d_lw = 'black', '-', 1.5
        elif should_show_f and 'f' not in inputs: d_col, d_ls, d_lw = 'red', '-', 2.5
        else: d_col, d_ls, d_lw = 'blue', '--', 1.5

        ax.plot([Bx, Dx], [By, Dy], color=d_col, linestyle=d_ls, linewidth=d_lw, alpha=0.8, zorder=4)
        mid = ((Bx+Dx)/2, (By+Dy)/2)
        ang_lbl_f = np.degrees(np.arctan2(Dy - By, Dx - Bx))
        if 90 < ang_lbl_f <= 270 or -270 <= ang_lbl_f < -90: ang_lbl_f += 180
        lbl_f = f"f={engine.fmt(d['f'],'f',for_plot=True)}" if should_show_f else "f (BD)"
        ax.text(mid[0], mid[1], lbl_f, ha='center', va='center', rotation=ang_lbl_f, color=d_col, fontsize=9, fontweight='bold', bbox=dict(facecolor='white', alpha=0.9, edgecolor='none', pad=0.2), zorder=5)

    if show_red_diag:
        if selected_diag == 'e': 
            c1x, c1y = (Ax+Bx+Cx)/3, (Ay+By+Cy)/3; c2x, c2y = (Ax+Dx+Cx)/3, (Ay+Dy+Cy)/3
            ax.text(c1x, c1y, "1", fontsize=30, color='gray', alpha=0.3, ha='center', va='center', fontweight='bold')
            ax.text(c2x, c2y, "2", fontsize=30, color='gray', alpha=0.3, ha='center', va='center', fontweight='bold')
        elif selected_diag == 'f':
            c1x, c1y = (Ax+Bx+Dx)/3, (Ay+By+Dy)/3; c2x, c2y = (Bx+Cx+Dx)/3, (By+Cy+Dy)/3
            ax.text(c1x, c1y, "1", fontsize=30, color='gray', alpha=0.3, ha='center', va='center', fontweight='bold')
            ax.text(c2x, c2y, "2", fontsize=30, color='gray', alpha=0.3, ha='center', va='center', fontweight='bold')

    r = max(d.get('a', 0), d.get('b', 0)) * 0.15
    def draw_wedge_custom(center, p_start, p_end, key_ang, color_base, force_label=None, is_partial=False, has_partials=False):
        is_known = key_ang in visible_keys
        if not is_known: return
        is_input = key_ang in inputs
        
        ang1 = np.degrees(np.arctan2(p_start[1]-center[1], p_start[0]-center[0]))
        ang2 = np.degrees(np.arctan2(p_end[1]-center[1], p_end[0]-center[0]))
        if (ang2 - ang1) % 360 <= 180: theta1, theta2 = ang1, ang2
        else: theta1, theta2 = ang2, ang1
        
        # Configurazione Colori e Stile (Giallo richiesto)
        if is_partial:
            face_c = '#FFF59D' # Giallo chiaro
            edge_c = '#FBC02D'
            alpha_val = 0.7
            r_mult = 1.0
            lbl_dist = 0.6
            f_size = 9
            z = 5
        else:
            face_c = '#FFCA28' # Giallo scuro (Ambra)
            edge_c = '#F57F17'
            alpha_val = 0.5
            z = 4
            if has_partials:
                r_mult = 1.4 # Raggio maggiore per totale
                lbl_dist = 0.85 # Etichetta più esterna
                f_size = 12 # Etichetta più grande
            else:
                r_mult = 1.0
                lbl_dist = 0.6
                f_size = 10

        label = force_label if force_label else f"${engine.get_sym(key_ang)}$"

        ax.add_patch(Wedge(center, r * r_mult, theta1, theta2, facecolor=face_c, edgecolor=edge_c, alpha=alpha_val, width=None, zorder=z))
        
        mid_ang = np.radians((theta1 + theta2)/2)
        lbl_r = r * r_mult * lbl_dist
        lbl_x = center[0] + lbl_r * np.cos(mid_ang)
        lbl_y = center[1] + lbl_r * np.sin(mid_ang)
        
        vec_to_G = np.array([Gx - center[0], Gy - center[1]])
        vec_to_Lbl = np.array([lbl_x - center[0], lbl_y - center[1]])
        if np.dot(vec_to_G, vec_to_Lbl) < 0:
            lbl_x = center[0] - lbl_r * np.cos(mid_ang)
            lbl_y = center[1] - lbl_r * np.sin(mid_ang)
            
        ax.text(lbl_x, lbl_y, label, fontsize=f_size, ha='center', va='center', color='black', fontweight='bold', zorder=z+1)

    # Check partials visibility
    vis_beta_p = 'beta1' in visible_keys or 'beta2' in visible_keys
    vis_alpha_p = 'alpha1' in visible_keys or 'alpha2' in visible_keys
    vis_gamma_p = 'gamma1' in visible_keys or 'gamma2' in visible_keys
    vis_delta_p = 'delta1' in visible_keys or 'delta2' in visible_keys

    draw_wedge_custom((Bx,By), (Ax,Ay), (Cx,Cy), 'beta', 'red', has_partials=vis_beta_p)
    if has_D:
        draw_wedge_custom((Ax,Ay), (Dx,Dy), (Bx,By), 'alpha', 'purple', has_partials=vis_alpha_p)
        draw_wedge_custom((Cx,Cy), (Bx,By), (Dx,Dy), 'gamma', 'green', has_partials=vis_gamma_p)
        draw_wedge_custom((Dx,Dy), (Cx,Cy), (Ax,Ay), 'delta', 'gray', has_partials=vis_delta_p)
    
    if 'alpha1' in d: draw_wedge_custom((Ax,Ay), (Bx,By), (Cx,Cy), 'alpha1', 'purple', force_label=engine.get_uni('alpha1'), is_partial=True)
    if 'alpha2' in d: draw_wedge_custom((Ax,Ay), (Cx,Cy), (Dx,Dy), 'alpha2', 'blue', force_label=engine.get_uni('alpha2'), is_partial=True)
    if 'gamma1' in d: draw_wedge_custom((Cx,Cy), (Bx,By), (Ax,Ay), 'gamma1', 'green', force_label=engine.get_uni('gamma1'), is_partial=True)
    if 'gamma2' in d: draw_wedge_custom((Cx,Cy), (Ax,Ay), (Dx,Dy), 'gamma2', 'orange', force_label=engine.get_uni('gamma2'), is_partial=True)
    if 'beta1' in d: draw_wedge_custom((Bx,By), (Ax,Ay), (Dx,Dy), 'beta1', 'red', force_label=engine.get_uni('beta1'), is_partial=True)
    if 'beta2' in d: draw_wedge_custom((Bx,By), (Cx,Cy), (Dx,Dy), 'beta2', 'orange', force_label=engine.get_uni('beta2'), is_partial=True)
    if 'delta1' in d: draw_wedge_custom((Dx,Dy), (Ax,Ay), (Bx,By), 'delta1', 'gray', force_label=engine.get_uni('delta1'), is_partial=True)
    if 'delta2' in d: draw_wedge_custom((Dx,Dy), (Cx,Cy), (Bx,By), 'delta2', 'blue', force_label=engine.get_uni('delta2'), is_partial=True)

    offset = r*0.4
    ax.text(Ax-offset, Ay-offset, 'A', fontweight='bold')
    ax.text(Bx+offset, By-offset, 'B', fontweight='bold')
    ax.text(Cx+offset, Cy+offset, 'C', fontweight='bold')
    if has_D: ax.text(Dx-offset, Dy+offset, 'D', fontweight='bold')

    ax.axis('equal')
    ax.axis('off')
    st.pyplot(fig)

# --- SIDEBAR (MODIFICATA COME RICHIESTO) ---
with st.sidebar:
    # FIX 3: POSIZIONE TUTOR (IN CIMA)
    st.header("🎓 Controllo Tutor")
    didattica_switch = st.checkbox("Attiva Modalità Tutor Interattivo", value=st.session_state.interactive_mode)
    if didattica_switch != st.session_state.interactive_mode:
        st.session_state.interactive_mode = didattica_switch
        clear_solution_state() # RESET PARZIALE: NON cancella input
        st.rerun()

    st.markdown("---")
    st.header("📂 Importazione Dati")
    uploaded_file = st.file_uploader("Carica file CSV", type=["csv"])
    if uploaded_file:
        try:
            df = pd.read_csv(uploaded_file, sep=';', decimal=',')
            st.session_state.uploaded_df = df # Persistenza df
        except: st.error("Errore lettura CSV")

    # ANTEPRIMA RIPRISTINATA (FIX 2)
    if st.session_state.get('uploaded_df') is not None:
        st.caption("Anteprima dati caricati:")
        st.dataframe(st.session_state.uploaded_df, height=200)
        
        df = st.session_state.uploaded_df
        row_opts = [f"Riga {i}: AB={r.get('AB','?')}" for i, r in df.iterrows()]
        sel_idx = st.selectbox("Scegli riga:", range(len(df)), format_func=lambda x: row_opts[x])
        
        if st.button("📥 IMPORTA DATI SELEZIONATI", type="secondary", use_container_width=True):
            r = df.iloc[sel_idx]
            
            # Reset inputs to avoid stale data
            keys_reset = [
                'in_side_a','in_side_b','in_side_c','in_side_d','in_e','in_f','in_area',
                'in_al','in_be','in_ga','in_de',
                'in_al_d','in_al_m','in_al_s',
                'in_be_d','in_be_m','in_be_s',
                'in_ga_d','in_ga_m','in_ga_s',
                'in_de_d','in_de_m','in_de_s'
            ]
            for k in keys_reset:
                if '_d' in k or '_m' in k: st.session_state[k] = 0
                else: st.session_state[k] = 0.0
            
            clear_solution_state()
            
            # Detect format (Enhanced)
            keys_check = ['ALFA','BETA','GAMMA','DELTA']
            detected_fmt = None
            
            if any(pd.notna(r.get(f"{k}_GON")) for k in keys_check): detected_fmt = 'GON (Centesimali)'
            elif any(pd.notna(r.get(f"{k}_SESS")) for k in keys_check): detected_fmt = 'DMS (Sessagesimali)'
            elif any(pd.notna(r.get(f"{k}_RAD")) for k in keys_check): detected_fmt = 'RAD (Radianti)'
            elif any(pd.notna(r.get(f"{k}_DEC")) for k in keys_check): detected_fmt = 'DEG (Decimali)'
            elif any(pd.notna(r.get(f"{k}_DEG")) for k in keys_check): detected_fmt = 'DEG (Decimali)'
            
            if not detected_fmt:
                # Heuristic: check for multiple dots in generic columns
                for k in keys_check:
                    if k in r and pd.notna(r[k]) and str(r[k]).count('.') >= 2:
                        detected_fmt = 'DMS (Sessagesimali)'; break
            
            if not detected_fmt: detected_fmt = st.session_state.get('fmt_in_box', 'GON (Centesimali)')
            
            st.session_state.input_fmt = detected_fmt
            st.session_state.fmt_in_box = detected_fmt
            st.session_state.data_imported = True
            st.session_state.fmt_out_box = '-- Seleziona --'
            
            # Load sides
            side_map = {'side_a': 'AB', 'side_b': 'BC', 'side_c': 'CD', 'side_d': 'DA'}
            for side_key, col_name in side_map.items():
                if col_name in r and pd.notna(r[col_name]):
                    st.session_state[f"in_{side_key}"] = float(r[col_name])
            if 'DIAG_AC' in r and pd.notna(r['DIAG_AC']): st.session_state.in_e = float(r['DIAG_AC'])
            if 'DIAG_BD' in r and pd.notna(r['DIAG_BD']): st.session_state.in_f = float(r['DIAG_BD'])
            if 'AREA' in r and pd.notna(r['AREA']): st.session_state.in_area = float(r['AREA'])
            
            # Load angles (raw values)
            for ang, col in [('al','ALFA'), ('be','BETA'), ('ga','GAMMA'), ('de','DELTA')]:
                val = None
                if f"{col}_GON" in r and pd.notna(r[f"{col}_GON"]): val = float(r[f"{col}_GON"])
                elif f"{col}_DEC" in r and pd.notna(r[f"{col}_DEC"]): val = float(r[f"{col}_DEC"])
                elif f"{col}_RAD" in r and pd.notna(r[f"{col}_RAD"]): val = float(r[f"{col}_RAD"])
                elif f"{col}_SESS" in r and pd.notna(r[f"{col}_SESS"]):
                    try:
                        parts = str(r[f"{col}_SESS"]).strip().split('.')
                        d = float(parts[0]) if len(parts) > 0 else 0
                        m = float(parts[1]) if len(parts) > 1 else 0
                        s = float(parts[2]) if len(parts) > 2 else 0
                        val = d + m/60 + s/3600
                        st.session_state[f"in_{ang}_d"] = int(d)
                        st.session_state[f"in_{ang}_m"] = int(m)
                        st.session_state[f"in_{ang}_s"] = s
                    except: pass
                elif col in r and pd.notna(r[col]): # Fallback
                    if st.session_state.input_fmt == 'DMS (Sessagesimali)':
                        d,m,s = parse_csv_dms(r[col])
                        st.session_state[f"in_{ang}_d"] = d
                        st.session_state[f"in_{ang}_m"] = m
                        st.session_state[f"in_{ang}_s"] = s
                        val = d + m/60 + s/3600
                    else:
                        try: val = float(str(r[col]).replace(',', '.'))
                        except: pass
                
                if val is not None: st.session_state[f"in_{ang}"] = val
            
            st.success(f"Dati importati! Formato rilevato: {st.session_state.input_fmt}")
            st.rerun()

    st.markdown("---")
    # FIX 2: CONVERSIONE ANGOLI MANUALE
    if st.session_state.get('data_imported', False):
        st.header("📐 Gestione Unità")
        col_u1, col_u2 = st.columns(2)

        opts = ['GON (Centesimali)', 'DMS (Sessagesimali)', 'DEG (Decimali)', 'RAD (Radianti)']
        opts_out_placeholder = ['-- Seleziona --'] + opts

        st.session_state.input_fmt = col_u1.selectbox("Formato Input (Attuale)", opts, key='fmt_in_box')
        st.session_state.target_fmt = col_u2.selectbox("Converti A", opts_out_placeholder, key='fmt_out_box')
        
        st.button("🔄 CONVERTI VALORI", use_container_width=True, on_click=manual_conversion_callback)

    st.markdown("### Input Manuale")
    if st.button("🗑️ RESET CAMPI", on_click=full_reset, use_container_width=True): pass
    
    u_code = get_unit_factor(st.session_state.input_fmt) # Solo visuale
    
    def in_ang_widget(lbl, k):
        if u_code == 'dms':
            st.markdown(f"**{lbl}**")
            c1,c2,c3 = st.columns([1,1,1])
            d = c1.number_input("°", key=f"{k}_d", step=1, format="%d")
            m = c2.number_input("'", key=f"{k}_m", step=1, format="%d", min_value=0, max_value=59)
            s = c3.number_input("''", key=f"{k}_s", step=0.1, format="%.2f", min_value=0.0, max_value=59.99)
            return np.radians(d + m/60 + s/3600) if (d!=0 or m!=0 or s!=0) else 0.0
        else:
            unit_sym = 'gon' if u_code == 'gon' else '°' if u_code == 'deg' else 'rad'
            val = st.number_input(f"{lbl} [{unit_sym}]", key=k, format="%g")
            if val == 0: return 0.0
            if u_code == 'gon': return val * (np.pi/200)
            if u_code == 'deg': return np.radians(val)
            return val

    c1, c2 = st.columns(2)
    with c1:
        st.number_input("Lato a (AB)", key='in_side_a', format="%g")
        st.number_input("Lato b (BC)", key='in_side_b', format="%g")
        st.number_input("Lato c (CD)", key='in_side_c', format="%g")
        st.number_input("Lato d (DA)", key='in_side_d', format="%g")
        st.number_input("Diag. AC (opz)", key='in_e', format="%g")
        st.number_input("Diag. BD (opz)", key='in_f', format="%g")
        st.number_input("Area (opz)", key='in_area', format="%g")
    with c2:
        ial = in_ang_widget("Angolo α (A)", 'in_al')
        ibe = in_ang_widget("Angolo β (B)", 'in_be')
        iga = in_ang_widget("Angolo γ (C)", 'in_ga')
        ide = in_ang_widget("Angolo δ (D)", 'in_de')
    
    st.markdown("---")
    dummy_eng = GeoSolverEngine()
    sel_targets = st.multiselect("🎯 Obiettivi (Opzionale)", list(dummy_eng.labels.keys()), format_func=lambda x: dummy_eng.get_name(x), key='user_targets')
    
    btn_txt = "🧑‍🏫 AVVIA LEZIONE" if st.session_state.interactive_mode else "🚀 CALCOLA"
    run = st.button(btn_txt, type="primary", use_container_width=True)

# --- LOGICA MAIN ---
if run:
    # Mapping Input -> Engine (a=AB, b=BC, c=CD, d=DA)
    raw = {'a':st.session_state.in_side_a, 'b':st.session_state.in_side_b, 'c':st.session_state.in_side_c, 'd':st.session_state.in_side_d,
           'e':st.session_state.in_e,'f':st.session_state.in_f,
           'alpha':ial,'beta':ibe,'gamma':iga,'delta':ide, 'Area':st.session_state.in_area}
    clean = {k:v for k,v in raw.items() if v is not None and v > 1e-9}
    
    if len(clean) < 3:
        st.error("⚠️ Inserisci almeno 3 valori.")
    else:
        eng = GeoSolverEngine()
        # Passiamo il formato corrente per calcoli corretti
        eng.set_dati(clean, get_unit_factor(st.session_state.input_fmt)) 
        eng.solve() 
        
        st.session_state.engine_instance = eng
        st.session_state.master_plan = eng.steps
        st.session_state.step_index = 0
        st.session_state.strategy_solved = False
        st.session_state.strategy_data = eng.get_strategy_hint() 
        st.session_state.current_available_vars = set(eng.input_snapshot.keys())
        st.session_state.goals_met = False
        
        if st.session_state.strategy_data is None: 
            st.session_state.strategy_solved = True
        
        st.rerun()

# VISUALIZZAZIONE
if st.session_state.get('engine_instance'):
    eng = st.session_state.engine_instance
    plan = st.session_state.master_plan
    idx = st.session_state.step_index
    targets = st.session_state.user_targets
    
    available_keys_now = set(eng.input_snapshot.keys())
    for k in range(idx):
        available_keys_now.add(plan[k]['target_key'])

    # Check Goals
    if targets and not st.session_state.goals_met:
        if all(t in available_keys_now for t in targets):
            st.session_state.goals_met = True

    c_left, c_right = st.columns([1, 1])
    
    with c_left:
        st.markdown("### 📐 Schema del Problema")
        if st.session_state.interactive_mode and not st.session_state.strategy_solved:
             st.info("Osserva la figura con i dati noti (lati neri continui, angoli evidenziati).")
             render_geometry_figure(eng, view_mode='input_only', step_idx_limit=0, plan=plan)
        elif st.session_state.interactive_mode and idx < len(plan) and not st.session_state.goals_met:
             render_geometry_figure(eng, view_mode='input_only', step_idx_limit=idx, plan=plan)
        else:
             limit = idx if st.session_state.interactive_mode else len(plan)
             render_geometry_figure(eng, view_mode='full_solved', step_idx_limit=limit, plan=plan)
    
    with c_right:
        st.markdown("### 📋 Dati Inseriti")
        st.markdown(make_compact_table(eng.input_snapshot, list(eng.labels.keys()), eng, is_input_table=True), unsafe_allow_html=True)
    
    # --- MODALITÀ ---
    if st.session_state.interactive_mode:
        if st.session_state.goals_met:
            st.markdown(f"""<div class='goal-box'>🎉 OBIETTIVI RAGGIUNTI: {", ".join([eng.get_name(t) for t in targets])}</div>""", unsafe_allow_html=True)
            
            st.markdown("### 📝 Svolgimento")
            for i in range(idx):
                s = plan[i]
                st.markdown(f"""<div class="step-container solved-step">✅ <b>{s["titolo"]}</b> <i>({s['method']})</i><br><span>{s["desc"]}</span></div>""", unsafe_allow_html=True)
                st.latex(s['latex_lit'] + r" \quad \longrightarrow \quad " + s['latex_num'])

            if len(eng.steps) > 0:
                st.markdown("---")
                st.markdown("### 📊 Risultati Finali")
                results_keys = ['a','b','c','d','e','f','alpha','beta','gamma','delta','Perimetro','Area']
                st.markdown(make_compact_table(eng.dati, results_keys, eng, exclude_keys=list(eng.input_snapshot.keys())), unsafe_allow_html=True)

        elif not st.session_state.strategy_solved and len(plan) > 0:
            st.markdown(f"""<div class='strategy-box'><div class='tutor-question'>🧠 Strategia Iniziale</div><p>Per risolvere il quadrilatero, dobbiamo dividerlo in due triangoli tracciando una diagonale. Quale diagonale vuoi usare come base per i calcoli? Scegli l'opzione che ti sembra più vantaggiosa in base ai dati noti.</p></div>""", unsafe_allow_html=True)
            if st.session_state.current_quiz_options is None:
                st.session_state.current_quiz_options = st.session_state.strategy_data
            
            opts = st.session_state.current_quiz_options
            if opts:
                cols = st.columns(len(opts))
                for i, opt in enumerate(opts):
                    if cols[i].button(opt['label'], key=f"strat_btn_{i}", use_container_width=True):
                        if opt['valid']:
                            st.success(f"✅ {opt['msg']}"); st.balloons()
                            st.session_state.strategy_solved = True
                            st.session_state.chosen_diag_strategy = opt['diag']
                            
                            # --- RE-SOLVE CON STRATEGIA FORZATA ---
                            # Rigeneriamo il piano di risoluzione basandoci ESCLUSIVAMENTE sulla diagonale scelta
                            old_eng = st.session_state.engine_instance
                            new_eng = GeoSolverEngine()
                            new_eng.set_dati(old_eng.input_snapshot, old_eng.unit)
                            new_eng.main_diagonal = opt['diag'] # Forzatura diagonale
                            new_eng.solve()
                            
                            st.session_state.engine_instance = new_eng
                            st.session_state.master_plan = new_eng.steps
                            st.session_state.step_index = 0
                            st.session_state.goals_met = False
                            st.session_state.quiz_options = None
                            st.session_state.quiz_target_options = None
                            # --------------------------------------
                            
                            st.rerun()
                        else: st.error(f"❌ {opt['msg']}")
        
        elif len(plan) > 0:
            st.markdown("### 📝 Svolgimento")
            
            if st.session_state.last_feedback:
                fb = st.session_state.last_feedback
                if fb['type'] == 'success': st.success(fb['msg'])
                elif fb['type'] == 'warning': st.warning(fb['msg'])
                elif fb['type'] == 'info': st.info(fb['msg'])
                st.session_state.last_feedback = None

            c1, c2 = st.columns([3,1])
            if c2.button("⬅️ Passo Indietro", use_container_width=True):
                if st.session_state.step_sub_state == 'ask_how': 
                    st.session_state.step_sub_state = 'ask_what'
                    st.session_state.quiz_options = None
                elif idx > 0:
                    st.session_state.step_index = max(0, idx - 1)
                    st.session_state.step_sub_state = 'ask_what'
                    st.session_state.goals_met = False
                    st.session_state.quiz_options = None
                    st.session_state.quiz_target_options = None
                st.rerun()

            for i in range(idx):
                s = plan[i]
                st.markdown(f"""<div class="step-container solved-step">✅ <b>{s["titolo"]}</b> <i>({s['method']})</i><br><span>{s["desc"]}</span></div>""", unsafe_allow_html=True)
                st.latex(s['latex_lit'] + r" \quad \longrightarrow \quad " + s['latex_num'])
                
                if 'alternatives' in s and 'valid_methods' in s and len(s['valid_methods']) > 1:
                    with st.expander(f"💡 Altre opzioni valide per questo passaggio"):
                        for m in s['valid_methods']:
                            if m != s['method'] and m in s['alternatives']:
                                st.markdown(f"**Se avessi scelto: {m}**")
                                st.latex(s['alternatives'][m]['lit'] + r" \quad \longrightarrow \quad " + s['alternatives'][m]['num'])
            
            if idx >= len(plan):
                st.success("🎉 Tutti i calcoli sono stati completati!")
                st.markdown("### 📊 Risultati Finali")
                results_keys = ['a','b','c','d','e','f','alpha','beta','gamma','delta','Perimetro','Area']
                st.markdown(make_compact_table(eng.dati, results_keys, eng, exclude_keys=list(eng.input_snapshot.keys())), unsafe_allow_html=True)
            else:
                curr = plan[idx]
                if st.session_state.step_sub_state == 'ask_what':
                    st.markdown(f"""<div class='tutor-box'><div class='tutor-question'>🎯 Cosa calcoliamo?</div><p>Step {idx+1}</p></div>""", unsafe_allow_html=True)
                    if st.session_state.quiz_target_options is None:
                        st.session_state.quiz_target_options = get_next_step_options(eng, idx, plan, available_keys_now)
                    
                    with st.form(f"step_what_{idx}"):
                        ans_label = st.radio("Scegli:", [o['label'] for o in st.session_state.quiz_target_options])
                        if st.form_submit_button("Conferma"):
                            chosen = next(o for o in st.session_state.quiz_target_options if o['label'] == ans_label)
                            
                            if not chosen['valid']:
                                if chosen['plan_idx'] == -1:
                                    st.error("Questo elemento non è calcolabile con i dati attuali o non è utile al momento.")
                                else:
                                    st.error("Non hai ancora i dati sufficienti per calcolare questo elemento! Devi trovare prima altri valori.")
                            else:
                                fut_idx = chosen['plan_idx']
                                
                                if fut_idx != idx:
                                    step = plan.pop(fut_idx); plan.insert(idx, step)
                                    st.session_state.master_plan = plan
                                    st.session_state.quiz_options = None; st.session_state.quiz_target_options = None
                                
                                st.session_state.step_sub_state = 'ask_how'
                                st.rerun()

                elif st.session_state.step_sub_state == 'ask_how':
                    # --- NEW: Dynamic Description ---
                    if hasattr(eng, 'generate_step_description'):
                        dyn_desc = eng.generate_step_description(curr['target_key'], available_keys_now)
                    else:
                        dyn_desc = None
                    final_desc = dyn_desc if dyn_desc else curr['desc']
                    # --------------------------------
                    st.markdown(f"""<div class='tutor-box'><div class='tutor-question'>🛠️ Come calcoliamo "{eng.get_name(curr['target_key'])}"?</div><div class='context-highlight'>{final_desc}</div></div>""", unsafe_allow_html=True)
                    
                    # --- DYNAMIC ALTERNATIVES INJECTION ---
                    target_key = curr['target_key']
                    is_angle = any(x in target_key for x in ['alpha','beta','gamma','delta'])
                    is_side = target_key in ['a','b','c','d','e','f']

                    updated_alts = curr.get('alternatives', {}).copy()
                    updated_methods = curr.get('valid_methods', []).copy()

                    if is_angle or is_side:
                        temp_dati = {k: eng.dati[k] for k in available_keys_now if k in eng.dati}
                        temp_eng = GeoSolverEngine()
                        temp_eng.dati = temp_dati
                        temp_eng.unit = eng.unit
                        res_val = eng.dati[target_key]

                        for t_def in eng.tri_defs:
                            if (is_angle and target_key in t_def['angles']) or (is_side and target_key in t_def['sides']):
                                if is_angle:
                                    updated_alts, updated_methods = temp_eng._generate_angle_alternatives(target_key, res_val, t_def, curr['method'], updated_alts, updated_methods)
                                elif is_side:
                                    updated_alts, updated_methods = temp_eng._generate_side_alternatives(target_key, res_val, t_def, curr['method'], updated_alts, updated_methods)
                    # --- END DYNAMIC INJECTION ---

                    # FILTERING LOGIC: Strict check against available_keys_now
                    final_valid_methods = []
                    final_alts = {}

                    for m in updated_methods:
                        deps = []
                        if m in updated_alts:
                            deps = updated_alts[m].get('deps', [])
                        elif m == curr['method']:
                            deps = curr.get('dependencies', [])
                        
                        if all(k in available_keys_now for k in deps):
                            final_valid_methods.append(m)
                            if m in updated_alts:
                                final_alts[m] = updated_alts[m]

                    updated_methods = final_valid_methods
                    updated_alts = final_alts

                    if st.session_state.quiz_options is None:
                        st.session_state.quiz_options = generate_method_distractors(final_valid_methods)
                    
                    with st.form(f"step_how_{idx}"):
                        ans = st.radio("Formula:", st.session_state.quiz_options)
                        if st.form_submit_button("Conferma"):
                            alts = updated_alts
                            valid_ms = updated_methods
                            
                            if ans in alts or (ans == curr['method'] and ans in valid_ms):
                                if ans in alts:
                                    plan[idx]['method'] = ans
                                    plan[idx]['latex_lit'] = alts[ans]['lit']
                                    plan[idx]['latex_num'] = alts[ans]['num']
                                
                                plan[idx]['alternatives'] = alts
                                plan[idx]['valid_methods'] = valid_ms
                                
                                other_valid = [m for m in valid_ms if m != ans]
                                if other_valid:
                                    msg = f"✅ Corretto! Nota che avresti potuto usare anche: {', '.join(other_valid)}. Vedi i dettagli nel riquadro espandibile sopra."
                                    st.session_state.last_feedback = {'type': 'success', 'msg': msg}
                                else:
                                    msg = f"✅ Corretto! Il metodo '{ans}' è valido."
                                    st.session_state.last_feedback = {'type': 'success', 'msg': msg}

                                st.session_state.step_index += 1; st.session_state.step_sub_state = 'ask_what'
                                st.session_state.quiz_options = None; st.session_state.quiz_target_options = None
                                st.rerun()
                            else: 
                                st.error("Metodo non corretto o non applicabile con i dati attuali. Riprova!")

    else:
        if len(plan) == 0: st.warning("Nessun calcolo possibile.")
        else:
            # Filtra i passaggi se ci sono obiettivi specifici
            steps_to_show = plan
            if targets:
                found_keys = set(eng.input_snapshot.keys())
                cut_idx = len(plan)
                for i, s in enumerate(plan):
                    found_keys.add(s['target_key'])
                    # Se tutti i target sono stati trovati, fermati qui
                    if all(t in found_keys for t in targets):
                        cut_idx = i + 1
                        break
                steps_to_show = plan[:cut_idx]

            st.markdown("### 📝 Svolgimento Completo")
            for s in steps_to_show:
                st.markdown(f"**{s['titolo']}** ({s['method']})")
                st.latex(s['latex_lit'] + r" \quad \longrightarrow \quad " + s['latex_num'])
                
                # Mostra alternative se presenti
                if 'alternatives' in s and len(s['alternatives']) > 1:
                    with st.expander("Metodi Alternativi Possibili"):
                        for method_name, alt_data in s['alternatives'].items():
                            if method_name != s['method']:
                                st.markdown(f"**Metodo:** {method_name}")
                                st.latex(alt_data['lit'] + r" \quad \longrightarrow \quad " + alt_data['num'])
                st.divider()

            st.markdown("### 📊 Risultati Finali")
            results_keys = ['a','b','c','d','e','f','alpha','beta','gamma','delta','Perimetro','Area']
            st.markdown(make_compact_table(eng.dati, results_keys, eng, exclude_keys=list(eng.input_snapshot.keys())), unsafe_allow_html=True)
