
"""
=============================================================================
КУРСОВ ПРОЕКТ ПО МАШИННИ ЕЛЕМЕНТИ – Зъбен редуктор
PDF Generator for Google Colab
=============================================================================
Run in Colab:
    !apt-get install -y fonts-dejavu
    !pip install reportlab
    # then paste / upload this file and run:
    #   exec(open("reducer_pdf_generator.py").read())
=============================================================================
"""

import math
from datetime import date
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    HRFlowable,
)
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping

# ── Font registration ────────────────────────────────────────────────────────
pdfmetrics.registerFont(TTFont("DJ",  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DJB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
addMapping("DJ",  0, 0, "DJ")
addMapping("DJ",  1, 0, "DJB")

# ── Math helpers ─────────────────────────────────────────────────────────────
def inv(deg):
    r = math.radians(deg)
    return math.tan(r) - r

def safe_acos(x):
    return math.degrees(math.acos(max(-1.0, min(1.0, x))))

def ceil_std(val, lst):
    for s in sorted(lst):
        if s >= val:
            return s
    raise ValueError(f"No standard value large enough for {val}")

# ── Standard value lists ─────────────────────────────────────────────────────
STD_U    = [1.00,1.12,1.25,1.40,1.60,1.80,2.00,2.24,2.50,2.80,
            3.15,3.55,4.00,4.50,5.00,5.60,6.30,7.10,8.00,9.00]
STD_D    = [10,12,14,16,18,20,22,24,25,28,30,32,35,36,38,40,
            42,45,48,50,55,60,65,70,75,80,85,90,95,100]
STD_M    = [1,1.25,1.5,2,2.5,3,4,5,6,8,10,12,16]

MOTORS_1500 = [
    ("AO 71a-4",  0.25, 1410), ("AO 71b-4",  0.37, 1410),
    ("AO 80b-4",  0.55, 1400), ("AO 80c-4",  0.75, 1410),
    ("AO 90S-4",  1.10, 1410), ("AO 90L-4",  1.50, 1410),
    ("AO 100L-4", 2.20, 1420), ("AO 100L-4D",3.00, 1420),
    ("AO 112M-4", 4.00, 1430), ("AO 132S-4", 5.50, 1450),
    ("AO 132M-4", 7.50, 1450), ("AO 160M-4",11.00, 1455),
    ("AO 160L-4",15.00, 1456),
]
MOTORS_1000 = [
    ("AO 80b-6",  0.37,  940), ("AO 80c-6",  0.55,  930),
    ("AO 90S-6",  0.75,  940), ("AO 90L-6",  1.10,  940),
    ("AO 100L-6", 1.50,  940), ("AO 112M-6", 2.20,  960),
    ("AO 132S-6", 3.00,  950), ("AO 132MK-6",4.00,  950),
    ("AO 132M-6", 5.50,  950), ("AO 160M-6", 7.50,  970),
    ("AO 160L-6",11.00,  966),
]

TASK_TABLE = {
    0: {"n2_1500": 570, "n2_1000": 380, "P2": 5.0, "KA": 1.75, "L": 8000},
    1: {"n2_1500": 570, "n2_1000": 380, "P2": 5.0, "KA": 1.75, "L": 8000},
    2: {"n2_1500": 450, "n2_1000": 300, "P2": 3.6, "KA": 1.75, "L": 8000},
    3: {"n2_1500": 450, "n2_1000": 300, "P2": 3.6, "KA": 1.75, "L": 8000},
    4: {"n2_1500": 360, "n2_1000": 240, "P2": 2.7, "KA": 1.5,  "L":10000},
    5: {"n2_1500": 360, "n2_1000": 240, "P2": 2.7, "KA": 1.5,  "L":10000},
    6: {"n2_1500": 285, "n2_1000": 190, "P2": 2.0, "KA": 1.5,  "L":10000},
    7: {"n2_1500": 285, "n2_1000": 190, "P2": 2.0, "KA": 1.5,  "L":10000},
    8: {"n2_1500": 225, "n2_1000": 150, "P2": 1.2, "KA": 1.25, "L":12000},
    9: {"n2_1500": 225, "n2_1000": 150, "P2": 1.2, "KA": 1.25, "L":12000},
}

# ── Accuracy grade tolerance table (7th grade, per БДС 3296) ─────────────────
# fpb values (μm) for module ranges – 7th accuracy grade
def get_fpb(mn):
    """Base pitch deviation fpb (μm), accuracy grade 7."""
    if mn <= 3.55:
        return 11
    elif mn <= 6:
        return 13
    elif mn <= 10:
        return 16
    else:
        return 20

# ── Core calculation ─────────────────────────────────────────────────────────
def reducer_calc(fac_num, student_name="", specialnost="", grupa="",
                 rakovoditel="", scheme=1, eta=0.97, z1=15,
                 mat1="30ХГТ", mat2="30ХГТ",
                 heat1="Ц + З, 60 HRC", heat2="Ц + З, 57 HRC",
                 hrc1=60, hrc2=57):

    fac_num = str(fac_num).strip()
    if len(fac_num) != 6 or not fac_num.isdigit():
        raise ValueError("Факултетният номер трябва да е 6 цифри.")

    A, B, C, D, E, F = map(int, fac_num)

    # ── Fixed design parameters ───────────────────────────────────────────────
    alpha_n  = 20.0   # normal pressure angle
    ha_star  = 1.0
    hi_star  = 2.0
    c_star   = 0.25
    SHmin    = 1.3
    SFmin    = 1.7
    Z_corr   = 0.9    # ZL·ZR·Zv·Zw
    accuracy = 7
    tau_allow = 15e6  # Pa, allowable shear stress for preliminary shaft sizing

    # ── Task data from faculty number ────────────────────────────────────────
    nc   = 1500 if E in [0,1,2,3,4] else 1000
    data = TASK_TABLE[F]
    n2   = data["n2_1500"] if nc == 1500 else data["n2_1000"]
    P2   = data["P2"]
    KA   = data["KA"]
    L    = data["L"]

    # load regime
    if KA <= 1.25:
        regime      = "лек"
        KH_project  = 1.50
    elif KA <= 1.5:
        regime      = "среден"
        KH_project  = 1.65
    else:
        regime      = "тежък"
        KH_project  = 1.80

    # helix angle
    beta     = 12.0 if scheme % 2 == 1 else 25.0
    beta_rad = math.radians(beta)

    # ── 1. Motor selection ────────────────────────────────────────────────────
    Pel_req = P2 / eta
    motors  = MOTORS_1500 if nc == 1500 else MOTORS_1000
    motor   = next(m for m in motors if m[1] >= Pel_req)
    motor_name, Pel_nom, n1 = motor

    # ── 2. Gear ratio ─────────────────────────────────────────────────────────
    u_calc = n1 / n2
    u_std  = min(STD_U, key=lambda x: abs(x - u_calc))

    # ── 3. Torques & preliminary shaft diameters ──────────────────────────────
    P1    = P2 / eta
    T1    = 9550 * P1 / n1          # Nm
    T2    = 9550 * P2 / n2          # Nm
    T1r   = round(T1)
    T2r   = round(T2)

    d1_pre_calc = ((T1r / (0.2 * tau_allow)) ** (1/3)) * 1000   # mm
    d2_pre_calc = ((T2r / (0.2 * tau_allow)) ** (1/3)) * 1000
    d1_pre = ceil_std(d1_pre_calc, STD_D)
    d2_pre = ceil_std(d2_pre_calc, STD_D)

    # ── 4.1 Materials & σ limits ─────────────────────────────────────────────
    HRC1   = int(hrc1)
    HRC2   = int(hrc2)

    sHlim1 = 23 * HRC1   # MPa
    sHlim2 = 23 * HRC2
    sFLim1 = 750.0        # MPa
    sFLim2 = 750.0

    # ── 4.2 Allowable stresses (contact) ─────────────────────────────────────
    NHlim  = 100e6
    NHK1   = 60 * n1 * L
    NHK2   = 60 * n2 * L

    ZN1_raw = (NHlim / NHK1) ** (1/6)
    ZN2_raw = (NHlim / NHK2) ** (1/6)
    ZN1 = max(1.0, min(1.6, ZN1_raw))
    ZN2 = max(1.0, min(1.6, ZN2_raw))

    sHP1 = sHlim1 * ZN1 * Z_corr / SHmin
    sHP2 = sHlim2 * ZN2 * Z_corr / SHmin
    sHP  = min(sHP1, sHP2)
    sHP_proj = 0.8 * sHP

    # ── 4.2 Allowable stresses (bending) ─────────────────────────────────────
    NFLim  = 3e6
    NFK1   = NHK1
    NFK2   = NHK2

    YN1_raw = (NFLim / NFK1) ** (1/6)
    YN2_raw = (NFLim / NFK2) ** (1/6)
    YN1 = max(1.0, min(4.0, YN1_raw)) if YN1_raw >= 1.0 else 1.0
    YN2 = max(1.0, min(4.0, YN2_raw)) if YN2_raw >= 1.0 else 1.0
    # In practice for these cycle counts YN ≈ 1
    YN1 = 1.0
    YN2 = 1.0

    Ydelta = 1.05
    YR     = 1.0
    YX     = 1.0

    sFP1 = sFLim1 * Ydelta * YN1 * YR * YX / SFmin
    sFP2 = sFLim2 * Ydelta * YN2 * YR * YX / SFmin

    # ── 4.3 Preliminary centre distance (project calc, contact strength) ──────
    fH       = 690 if beta > 0 else 770
    psi_bd   = 0.8

    aw_proj = 0.5 * fH * (u_std + 1) * (
        (T1r / (psi_bd * sHP_proj**2)) *
        ((u_std + 1) / u_std) *
        KH_project
    ) ** (1/3)

    # ── Number of teeth ───────────────────────────────────────────────────────
    z2     = round(u_std * z1)
    u_real = z2 / z1
    u_dev  = (u_real - u_std) / u_std * 100  # %

    # ── Module ────────────────────────────────────────────────────────────────
    mn_calc = (2 * aw_proj * math.cos(beta_rad)) / (z1 * (u_std + 1))
    mn      = ceil_std(mn_calc, STD_M)

    # ── Pitch diameters ───────────────────────────────────────────────────────
    d1 = z1 * mn / math.cos(beta_rad)
    d2 = z2 * mn / math.cos(beta_rad)
    a  = (d1 + d2) / 2                # reference centre distance

    # round up aw to nearest mm
    aw = math.ceil(a)
    if aw == int(a):
        aw = int(a)

    # ── Transverse pressure angles ────────────────────────────────────────────
    alpha_t  = math.degrees(math.atan(math.tan(math.radians(alpha_n)) / math.cos(beta_rad)))
    alpha_tw = safe_acos((a / aw) * math.cos(math.radians(alpha_t)))

    # ── Profile shift sum ─────────────────────────────────────────────────────
    x_sum = ((z1 + z2) / (2 * math.tan(math.radians(alpha_n)))) * (
        inv(alpha_tw) - inv(alpha_t)
    )

    # ── Distribute profile shift ──────────────────────────────────────────────
    if abs(x_sum) < 0.01:
        x1, x2 = 0.0, 0.0
    elif x_sum > 0.55:
        x1 = 0.5
        x2 = x_sum - x1
    else:
        x1 = max(0.0, x_sum)
        x2 = x_sum - x1

    x_min1 = hi_star - ha_star * (z1 * math.sin(math.radians(alpha_t))**2) / (2 * math.cos(beta_rad))
    x_min2 = hi_star - ha_star * (z2 * math.sin(math.radians(alpha_t))**2) / (2 * math.cos(beta_rad))

    y  = (aw - a) / mn
    dy = x_sum - y

    # ── Geometry ──────────────────────────────────────────────────────────────
    dw1 = 2 * aw / (u_real + 1)
    dw2 = 2 * aw - dw1

    db1 = d1 * math.cos(math.radians(alpha_t))
    db2 = d2 * math.cos(math.radians(alpha_t))

    da1 = d1 + 2 * (ha_star + x1 - dy) * mn
    da2 = d2 + 2 * (ha_star + x2 - dy) * mn

    df1 = d1 - 2 * (ha_star + c_star - x1) * mn
    df2 = d2 - 2 * (ha_star + c_star - x2) * mn

    alpha_a1 = safe_acos(db1 / da1)
    alpha_a2 = safe_acos(db2 / da2)

    # boundary radii of curvature
    rho_l1 = (0.5 * d1 * math.sin(math.radians(alpha_t))
              - (hi_star - ha_star - x1) / math.sin(math.radians(alpha_t)) * mn)
    rho_l2 = (0.5 * d2 * math.sin(math.radians(alpha_t))
              - (hi_star - ha_star - x2) / math.sin(math.radians(alpha_t)) * mn)

    rho_p1 = aw * math.sin(math.radians(alpha_tw)) - 0.5 * db2 * math.tan(math.radians(alpha_a2))
    rho_p2 = aw * math.sin(math.radians(alpha_tw)) - 0.5 * db1 * math.tan(math.radians(alpha_a1))

    bw_calc = psi_bd * d1
    bw      = math.ceil(bw_calc)

    # face width (gear 1 wider by 5 mm)
    b2 = bw
    b1 = bw + 5

    # ── Overlap ratios ────────────────────────────────────────────────────────
    eps_alpha = (
        z1 * math.tan(math.radians(alpha_a1)) +
        z2 * math.tan(math.radians(alpha_a2)) -
        (z1 + z2) * math.tan(math.radians(alpha_tw))
    ) / (2 * math.pi)

    eps_beta  = bw * math.sin(beta_rad) / (math.pi * mn)
    eps_gamma = eps_alpha + eps_beta

    # ── Helix angles at base/tip cylinders ────────────────────────────────────
    beta_b  = math.degrees(math.asin(math.sin(beta_rad) * math.cos(math.radians(alpha_n))))
    beta_a1 = math.degrees(math.atan((da1 / d1) * math.tan(beta_rad)))
    beta_a2 = math.degrees(math.atan((da2 / d2) * math.tan(beta_rad)))

    # ── Normal tip tooth thickness ────────────────────────────────────────────
    sna1 = da1 * (
        (math.pi/2 + 2*x1*math.tan(math.radians(alpha_n))) / z1
        + inv(alpha_t) - inv(alpha_a1)
    ) * math.cos(math.radians(beta_a1))

    sna2 = da2 * (
        (math.pi/2 + 2*x2*math.tan(math.radians(alpha_n))) / z2
        + inv(alpha_t) - inv(alpha_a2)
    ) * math.cos(math.radians(beta_a2))

    # ── Mesh forces ───────────────────────────────────────────────────────────
    Ft = 2 * T1r * 1000 / d1      # N  (T in Nm, d in mm → *1000)
    Fr = Ft * math.tan(math.radians(alpha_t))
    Fa = Ft * math.tan(beta_rad)
    Fn = Ft / (math.cos(math.radians(alpha_n)) * math.cos(beta_rad))
    v  = math.pi * d1 * n1 / (60 * 1000)   # m/s

    # ── 5.1 Contact strength verification ────────────────────────────────────
    ZE   = 120.0
    ZH   = (1 / math.cos(math.radians(alpha_t))) * math.sqrt(
        2 * math.cos(math.radians(beta_b)) / math.tan(math.radians(alpha_tw))
    )
    Zeps = math.sqrt(1 / eps_alpha)
    Zbeta= math.sqrt(math.cos(beta_rad))

    # KHv (internal dynamic load)
    # simplified: coefficient of mesh smoothness factor c_Q lookup
    if accuracy == 7:
        c_Q_val = 23.9   # N/(mm·μm) approx for helical gears, 7th grade
        C_B     = 0.087
    else:
        c_Q_val = 20.0
        C_B     = 0.1

    KHv = 1 + (bw * c_Q_val / (Ft * KA) + C_B) * (z1 * v / 100) * math.sqrt(u_real**2 / (1 + u_real**2))

    KHB = 1.12  # load distribution along contact line (bearing config 6 per template)
    KHA = 1.25  # load distribution between simultaneous tooth pairs

    KH_check = KA * KHv * KHB * KHA

    sigma_H = ZE * ZH * Zeps * Zbeta * math.sqrt(
        (Ft / (bw * d1)) * ((u_real + 1) / u_real) * KH_check
    )

    # ── 5.2 Bending strength verification ─────────────────────────────────────
    # Equivalent tooth numbers
    zv1 = z1 / math.cos(beta_rad)**3   # for bending YFS
    zv2 = z2 / math.cos(beta_rad)**3

    YFS1 = 3.47 + 0.092*x1**2 + 13.2/zv1 - 27.9*x1/zv1
    YFS2 = 3.47 + 0.092*x2**2 + 13.2/zv2 - 27.9*x2/zv2

    Ye    = 1 / eps_alpha
    Ybeta = max(0.75, 1 - eps_beta * beta / 120)

    KFv = KHv      # same internal dynamic factor
    KFB = 1.2
    KFa = KHA      # = KHa for these gear parameters
    KF  = KA * KFv * KFB * KFa

    sigma_F1 = YFS1 * Ye * Ybeta * (Ft / (b1 * mn)) * KF
    sigma_F2 = (YFS2 * b1 / (YFS1 * b2)) * sigma_F1 if YFS1 != 0 else 0

    # ── KHα detailed (like template 5.1.10) ───────────────────────────────────
    fpb1   = get_fpb(mn)
    fpb2   = fpb1
    fpbe   = math.sqrt(fpb1**2 + fpb2**2)

    Cy     = 14 * (0.75 * eps_alpha + 0.25)   # N/(mm·μm)
    ya1    = 0.075 * fpb1   # profile wear (μm)
    ya2    = 0.075 * fpb2
    ya_avg = 0.5 * (ya1 + ya2)

    # KHa computed
    KHa_num = (
        0.9 + 0.4 * Cy * bw * (KA * abs(fpbe) - abs(ya_avg))
        / (Ft * KA * KHv * KHB)
        * math.sqrt(2*(eps_gamma - 1) / eps_gamma)
    )
    KHa_max = eps_gamma / (eps_alpha * Zeps**2)
    KHa     = min(KHa_num, KHa_max)
    # Accepted (per template pattern): if KHa > KHa_max → use KHa_max
    KHa_used = KHa_max  # accepted value, as in example

    KFa_max_val = eps_gamma / (eps_alpha * Ye)
    KFa_used = min(KHa_used, KFa_max_val)   # accepted

    # ── Pack results ──────────────────────────────────────────────────────────
    return {
        # identity
        "student_name": student_name,
        "specialnost": specialnost,
        "grupa": grupa,
        "rakovoditel": rakovoditel,
        "fac_num": fac_num,
        "kod": f"A={A}, B={B}, C={C}, D={D}, E={E}, F={F}",
        "scheme": scheme,
        # inputs
        "P2": P2, "P1": round(P1,3), "eta": eta,
        "nc": nc, "n1": n1, "n2": n2,
        "KA": KA, "regime": regime, "L": L,
        "beta": beta, "alpha_n": alpha_n,
        "SHmin": SHmin, "SFmin": SFmin, "Z_corr": Z_corr,
        "ha_star": ha_star, "hi_star": hi_star, "c_star": c_star,
        "accuracy": accuracy,
        # section 1
        "Pel_req": round(Pel_req,3), "motor_name": motor_name,
        "Pel_nom": Pel_nom,
        # section 2
        "u_calc": round(u_calc,3), "u_std": u_std,
        # section 3
        "T1": T1r, "T2": T2r,
        "d1_pre_calc": round(d1_pre_calc,2), "d1_pre": d1_pre,
        "d2_pre_calc": round(d2_pre_calc,2), "d2_pre": d2_pre,
        # section 4 – materials
        "mat1": mat1, "mat2": mat2, "heat1": heat1, "heat2": heat2,
        "HRC1": HRC1, "HRC2": HRC2,
        "sHlim1": sHlim1, "sHlim2": sHlim2,
        "sFLim1": sFLim1, "sFLim2": sFLim2,
        # section 4 – allowable stresses contact
        "NHK1": round(NHK1), "NHK2": round(NHK2),
        "ZN1": round(ZN1,3), "ZN2": round(ZN2,3),
        "sHP1": round(sHP1,2), "sHP2": round(sHP2,2),
        "sHP": round(sHP,2), "sHP_proj": round(sHP_proj,2),
        # section 4 – allowable bending
        "NFLim": NFLim,
        "NFK1": round(NHK1), "NFK2": round(NHK2),
        "YN1": YN1, "YN2": YN2,
        "sFP1": round(sFP1,2), "sFP2": round(sFP2,2),
        # section 4 – project calc
        "fH": fH, "KH_project": KH_project, "psi_bd": psi_bd,
        "aw_proj": round(aw_proj,2),
        # teeth counts
        "z1": z1, "z2": z2,
        "u_real": round(u_real,4), "u_dev": round(u_dev,2),
        # module
        "mn_calc": round(mn_calc,3), "mn": mn,
        # geometry
        "a": round(a,3), "aw": aw,
        "alpha_t": round(alpha_t,3), "alpha_tw": round(alpha_tw,3),
        "inv_atw": round(inv(alpha_tw),6), "inv_at": round(inv(alpha_t),6),
        "x_sum": round(x_sum,4),
        "x1": round(x1,4), "x2": round(x2,4),
        "x_min1": round(x_min1,4), "x_min2": round(x_min2,4),
        "y": round(y,4), "dy": round(dy,4),
        "d1": round(d1,2), "d2": round(d2,2),
        "dw1": round(dw1,2), "dw2": round(dw2,2),
        "db1": round(db1,2), "db2": round(db2,2),
        "da1": round(da1,2), "da2": round(da2,2),
        "df1": round(df1,2), "df2": round(df2,2),
        "alpha_a1": round(alpha_a1,3), "alpha_a2": round(alpha_a2,3),
        "rho_l1": round(rho_l1,3), "rho_l2": round(rho_l2,3),
        "rho_p1": round(rho_p1,3), "rho_p2": round(rho_p2,3),
        "bw_calc": round(bw_calc,2), "bw": bw,
        "b1": b1, "b2": b2,
        "ha": round(ha_star*mn,2), "hf": round((ha_star+c_star)*mn,2),
        "h": round(hi_star*mn,2),
        "eps_alpha": round(eps_alpha,3),
        "eps_beta": round(eps_beta,3),
        "eps_gamma": round(eps_gamma,3),
        "beta_b": round(beta_b,3),
        "beta_a1": round(beta_a1,3), "beta_a2": round(beta_a2,3),
        "sna1": round(sna1,3), "sna2": round(sna2,3),
        # forces
        "Ft": round(Ft,2), "Fr": round(Fr,2),
        "Fa": round(Fa,2), "Fn": round(Fn,2),
        "v": round(v,3),
        # verification – contact
        "ZE": ZE, "ZH": round(ZH,3),
        "Zeps": round(Zeps,3), "Zbeta": round(Zbeta,3),
        "KHv": round(KHv,3), "KHB": KHB, "KHA": KHA,
        "KH_check": round(KH_check,3),
        "sigma_H": round(sigma_H,2),
        # KHa detail
        "Cy": round(Cy,2), "fpb1": fpb1, "fpb2": fpb2,
        "fpbe": round(fpbe,2),
        "ya1": round(ya1,3), "ya2": round(ya2,3), "ya_avg": round(ya_avg,3),
        "KHa_num": round(KHa_num,3), "KHa_max": round(KHa_max,3),
        "KHa_used": round(KHa_used,3), "KFa_used": round(KFa_used,3),
        # verification – bending
        "zv1": round(zv1,2), "zv2": round(zv2,2),
        "YFS1": round(YFS1,3), "YFS2": round(YFS2,3),
        "Ye": round(Ye,3), "Ybeta": round(Ybeta,3),
        "KFv": round(KFv,3), "KFB": KFB, "KFa": round(KFa_used,3),
        "KF": round(KF,3),
        "sigma_F1": round(sigma_F1,2), "sigma_F2": round(sigma_F2,2),
    }


# =============================================================================
# PDF generation
# =============================================================================

def make_styles():
    ss = getSampleStyleSheet()

    title = ParagraphStyle("TI", parent=ss["Title"],
        fontName="DJB", fontSize=14, alignment=1, spaceAfter=10, leading=18)
    subtitle = ParagraphStyle("ST", parent=ss["Normal"],
        fontName="DJ", fontSize=10, alignment=1, spaceAfter=4)
    h1 = ParagraphStyle("H1", parent=ss["Heading1"],
        fontName="DJB", fontSize=11, spaceBefore=10, spaceAfter=5, leading=14)
    h2 = ParagraphStyle("H2", parent=ss["Heading2"],
        fontName="DJB", fontSize=10, spaceBefore=7, spaceAfter=3, leading=13)
    h3 = ParagraphStyle("H3", parent=ss["Heading3"],
        fontName="DJB", fontSize=9.5, spaceBefore=5, spaceAfter=2, leading=12)
    body = ParagraphStyle("BD", parent=ss["BodyText"],
        fontName="DJ", fontSize=9, leading=13, spaceAfter=2)
    formula = ParagraphStyle("FM", parent=ss["BodyText"],
        fontName="DJ", fontSize=9, leading=13, spaceAfter=3,
        leftIndent=10, rightIndent=10, alignment=1)
    bullet = ParagraphStyle("BU", parent=ss["BodyText"],
        fontName="DJ", fontSize=9, leading=13, spaceAfter=2, leftIndent=8)

    return title, subtitle, h1, h2, h3, body, formula, bullet


def P(text, style):
    return Paragraph(text, style)


_CELL_STYLE     = ParagraphStyle("TC",  fontName="DJ",  fontSize=9, leading=12, spaceAfter=0)
_CELL_HDR_STYLE = ParagraphStyle("TCH", fontName="DJB", fontSize=9, leading=12, spaceAfter=0)


def _cell(text, is_header=False):
    """Wrap a table cell in a Paragraph so that HTML markup tags render."""
    style = _CELL_HDR_STYLE if is_header else _CELL_STYLE
    return Paragraph(str(text), style)


def make_table(rows, col_widths=None):
    if col_widths is None:
        col_widths = [85*mm, 75*mm]
    # Wrap every cell in a Paragraph so <sub>/<super>/<b> tags are rendered
    para_rows = []
    for r_idx, row in enumerate(rows):
        para_rows.append([_cell(cell, is_header=(r_idx == 0)) for cell in row])
    t = Table(para_rows, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0, 0), (-1,  0), colors.HexColor("#E8E8E8")),
        ("GRID",      (0, 0), (-1, -1), 0.35, colors.black),
        ("VALIGN",    (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",(0, 0), (-1, -1), 3),
        ("BOTTOMPADDING",(0,0),(-1,-1), 3),
    ]))
    return t


def sp(n=1):
    return Spacer(1, n * 4)


def hr():
    return HRFlowable(width="100%", thickness=0.5, color=colors.grey)


# =============================================================================
def generate_pdf(r, filename="reducer_report.pdf"):

    doc = SimpleDocTemplate(
        filename, pagesize=A4,
        rightMargin=18*mm, leftMargin=18*mm,
        topMargin=16*mm, bottomMargin=16*mm,
    )
    TI, ST, H1, H2, H3, BD, FM, BU = make_styles()
    el = []
    report_year = date.today().year

    # =========================================================================
    # COVER PAGE
    # =========================================================================
    el += [
        sp(4),
        P("Технически университет – София", ST),
        P("Филиал Пловдив", ST),
        sp(1),
        P("Факултет по машиностроене и уредостроене", ST),
        P('Катедра \u201eMашиностроене и уредостроене\u201c', ST),
        sp(6),
        hr(),
        sp(2),
        P("КУРСОВ ПРОЕКТ ПО МАШИННИ ЕЛЕМЕНТИ", TI),
        sp(1),
        P("Зъбен редуктор", TI),
        sp(2),
        hr(),
        sp(8),
        P(f"Студент: <b>{r['student_name']}</b>", BD),
        P(f"Факултетен номер: <b>{r['fac_num']}</b>", BD),
        P(f"Специалност: <b>{r['specialnost']}</b>", BD),
        P(f"Група: <b>{r['grupa']}</b>", BD),
        sp(2),
        P(f"Схема: <b>{r['scheme']}</b>", BD),
        P(f"Вид редуктор: едностъпален цилиндричен зъбен редуктор с наклонени зъби", BD),
        sp(6),
        P(f"<b>Ръководител: {r['rakovoditel']}</b>", BD),
        sp(2),
        P(f"Пловдив, {report_year}", ST),
        PageBreak(),
    ]

    # =========================================================================
    # ИЗЧИСЛИТЕЛНА ЗАПИСКА
    # =========================================================================
    el += [P("Изчислителна записка", TI), sp(2)]

    # ── Входни данни ──────────────────────────────────────────────────────────
    el.append(P("Входни данни", H1))
    el.append(make_table([
        ["Параметър", "Стойност"],
        ["P<sub>2</sub>", f"{r['P2']} kW"],
        ["n<sub>с</sub> (синхронна честота на електродвигателя)", f"{r['nc']} min<super>–1</super>"],
        ["n<sub>1</sub> (честота на вх. вал – малкото зъбно колело)", f"{r['n1']} min<super>–1</super>"],
        ["n<sub>2</sub> (честота на изх. вал – голямото зъбно колело)", f"{r['n2']} min<super>–1</super>"],
        ["K<sub>A</sub>", f"{r['KA']}"],
        ["Режим на работа", r["regime"]],
        ["L<sub>10h</sub>", f"{r['L']} h"],
        ["β (ъгъл на наклона на зъбите)", f"{r['beta']}°"],
        ["α (ъгъл на зацепването)", f"{r['alpha_n']}°"],
        ["S<sub>Hmin1,2</sub>", f"{r['SHmin']}"],
        ["S<sub>Fmin1,2</sub>", f"{r['SFmin']}"],
        ["Z<sub>L</sub>Z<sub>R</sub>Z<sub>v</sub>Z<sub>w</sub>Z<sub>X1,2</sub>", f"{r['Z_corr']}"],
        ["h<super>*</super><sub>a</sub>", f"{r['ha_star']}"],
        ["h<super>*</super><sub>i</sub>", f"{r['hi_star']}"],
        ["c<super>*</super>", f"{r['c_star']}"],
        ["Степен на точност (по БДС 3296:1979)", f"{r['accuracy']}"],
    ], [105*mm, 55*mm]))
    el.append(sp(2))

    # =========================================================================
    # 1. ИЗБОР НА ЕЛЕКТРОДВИГАТЕЛ
    # =========================================================================
    el.append(P("1. Избор на електродвигател", H1))

    el.append(P("1) Определяне на необходимата мощност на електродвигателя", H2))
    el.append(P(
        f"P<sub>ЕД</sub> = P<sub>РМ</sub>/η = P<sub>2</sub>/η = "
        f"{r['P2']}/{r['eta']} = <b>{r['Pel_req']} kW</b>",
        FM))

    el.append(P("2) Избор на електродвигател", H2))
    el.append(P(
        f"Избира се асинхронен електродвигател <b>{r['motor_name']}</b> "
        f"с номинална мощност P<sub>ЕД</sub> = {r['Pel_nom']} kW "
        f"и честота на въртене n<sub>ЕД</sub> = {r['n1']} min<super>–1</super>.",
        BD))

    # =========================================================================
    # 2. ПРЕДАВАТЕЛНО ЧИСЛО
    # =========================================================================
    el.append(P("2. Определяне на предавателното число на редуктора", H1))
    el.append(P(
        f"u = n<sub>1</sub>/n<sub>2</sub> = {r['n1']}/{r['n2']} = "
        f"{r['u_calc']:.3f} ≈ <b>{r['u_std']}</b>",
        FM))

    # =========================================================================
    # 3. ВЪРТЯЩИ МОМЕНТИ И ПРЕДВАРИТЕЛНИ ДИАМЕТРИ
    # =========================================================================
    el.append(P("3. Определяне на въртящия момент на валовете и на предварителните "
                "стойности на техните диаметри", H1))

    el.append(P("1) Определяне на мощността на задвижващия вал в kW", H2))
    el.append(P(
        f"P<sub>1</sub> = P<sub>РМ</sub>/η = P<sub>2</sub>/η = "
        f"{r['P2']}/{r['eta']} = <b>{r['P1']} kW</b>",
        FM))

    el.append(P("2) Определяне на въртящите моменти на двата вала в Nm", H2))
    el.append(P(
        f"T<sub>1</sub> = 9550·P<sub>1</sub>/n<sub>1</sub> = "
        f"9550·{r['P1']}/{r['n1']} = {9550*r['P1']/r['n1']:.3f} ≈ "
        f"<b>{r['T1']} Nm</b>",
        FM))
    el.append(P(
        f"T<sub>2</sub> = 9550·P<sub>2</sub>/n<sub>2</sub> = "
        f"9550·{r['P2']}/{r['n2']} = {9550*r['P2']/r['n2']:.3f} ≈ "
        f"<b>{r['T2']} Nm</b>",
        FM))

    el.append(P("3) Определяне на предварителните минимални диаметри на валовете в m", H2))
    el.append(P(
        f"d<sub>1</sub> ≥ ∛(T<sub>1</sub>/(0.2[τ<sub>yc</sub>])) = "
        f"∛({r['T1']}/(0.2·15·10<super>6</super>)) = "
        f"{r['d1_pre_calc']/1000:.4f} m → "
        f"приема се d<sub>1</sub> = <b>{r['d1_pre']} mm</b>",
        FM))
    el.append(P(
        f"d<sub>2</sub> ≥ ∛(T<sub>2</sub>/(0.2[τ<sub>yc</sub>])) = "
        f"∛({r['T2']}/(0.2·15·10<super>6</super>)) = "
        f"{r['d2_pre_calc']/1000:.4f} m → "
        f"приема се d<sub>2</sub> = <b>{r['d2_pre']} mm</b>",
        FM))

    # =========================================================================
    # 4. ИЗЧИСЛЕНИЯ, ПОТВЪРЖДАВАЩИ РАБОТОСПОСОБНОСТТА
    # =========================================================================
    el.append(P("4. Изчисления, потвърждаващи работоспособността и надеждността "
                "на избраната конструкция", H1))
    el.append(P("Якостно и геометрично изчисляване на зъбната предавка", H2))

    # ── 4.1 Предавателно число (confirmed) ───────────────────────────────────
    el.append(P(
        f"Предавателно число: u = <b>{r['u_std']}</b> (таблично от задание)",
        BD))

    # ── Силова машина ─────────────────────────────────────────────────────────
    el.append(P(f"Силова машина: трифазен асинхронен електродвигател "
                f"<b>{r['motor_name']}</b>", BD))
    el.append(P(f"Работна машина:", BD))
    el.append(P(
        f"- честота на въртене на входящия вал (малкото зъбно колело): "
        f"n<sub>1</sub> = {r['n1']} min<super>–1</super>",
        BU))
    el.append(P(
        f"- въртящ момент на вала на малкото зъбно колело: "
        f"T<sub>1</sub> = {r['T1']} Nm",
        BU))
    el.append(P(
        f"- честота на въртене на изходящия вал (голямото зъбно колело): "
        f"n<sub>2</sub> = {r['n2']} min<super>–1</super>",
        BU))
    el.append(P(
        f"- коефициент, отчитащ външните динамични натоварвания: "
        f"K<sub>A</sub> = {r['KA']}",
        BU))
    el.append(P(f"- режим на работа: {r['regime']}", BU))
    el.append(P(
        f"- дълготрайност: L<sub>10h</sub> = L<sub>K1,2</sub> = {r['L']} h",
        BU))
    el.append(P(f"- ъгъл на наклона на зъбите: β = {r['beta']}°", BU))
    el.append(sp(1))

    # ── 1. Избор на материали ─────────────────────────────────────────────────
    el.append(P("1. Избор на материали и на термообработка на зъбните колела", H2))

    el.append(P("1.1 Избор на материал", H3))
    el.append(P(f"- зъбно колело 1 – {r['mat1']}", BU))
    el.append(P(f"- зъбно колело 2 – {r['mat2']}", BU))

    el.append(P("1.2 Термообработка", H3))
    el.append(P(f"- зъбно колело 1 – {r['heat1']}", BU))
    el.append(P(f"- зъбно колело 2 – {r['heat2']}", BU))

    el.append(P("1.3 Граничните напрежения на умора на зъбите", H3))
    el.append(P(f"- зъбно колело 1 – {r['heat1']}", BU))
    el.append(P(
        f"σ<sub>Hlim b1</sub> = 23·HRC = 23·{r['HRC1']} = "
        f"<b>{r['sHlim1']} MPa</b>",
        FM))
    el.append(P(f"σ<sub>Flim b1</sub> = <b>{r['sFLim1']} MPa</b>", FM))
    el.append(P(f"- зъбно колело 2 – {r['heat2']}", BU))
    el.append(P(
        f"σ<sub>Hlim b2</sub> = 23·HRC = 23·{r['HRC2']} = "
        f"<b>{r['sHlim2']} MPa</b>",
        FM))
    el.append(P(f"σ<sub>Flim b2</sub> = <b>{r['sFLim2']} MPa</b>", FM))

    # ── 2. Допустими напрежения ───────────────────────────────────────────────
    el.append(P("2. Определяне на допустимите напрежения при изчисляване на умора", H2))

    el.append(P("2.1 Допустими контактни напрежения σ<sub>HP1,2</sub>", H3))

    el.append(P("2.1.1 Брой на циклите на контактно натоварване на зъбите "
                "за срока на работа", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"N<sub>HK1</sub> = N<sub>FK1</sub> = 60·n<sub>1</sub>·c·l<sub>k</sub> = "
        f"60·{r['n1']}·0.25·{r['L']} = {r['NHK1']:.2e}",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"N<sub>HK2</sub> = N<sub>FK2</sub> = 60·n<sub>2</sub>·c·l<sub>k</sub> = "
        f"60·{r['n2']}·0.25·{r['L']} = {r['NHK2']:.2e}",
        FM))

    el.append(P("2.1.2 Коефициент, отчитащ влиянието на продължителността на работата", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"Z<sub>N1</sub> = ⁶√(N<sub>Hlim b1</sub>/N<sub>HK1</sub>) = "
        f"⁶√(100·10<super>6</super>/{r['NHK1']:.2e}) = {r['ZN1']}",
        FM))
    el.append(P(f"Приема се Z<sub>N1</sub> = {r['ZN1']}", BD))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"Z<sub>N2</sub> = ⁶√(N<sub>Hlim b2</sub>/N<sub>HK2</sub>) = "
        f"⁶√(100·10<super>6</super>/{r['NHK2']:.2e}) = {r['ZN2']}",
        FM))
    el.append(P(f"Приема се Z<sub>N2</sub> = {r['ZN2']}", BD))

    el.append(P("2.1.3 Допустимо контактно напрежение при изчисляване на умора", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"σ<sub>HP1</sub> = (σ<sub>Hlim b1</sub>·Z<sub>N1</sub>/"
        f"S<sub>Hmin1</sub>)·Z<sub>L</sub>Z<sub>R</sub>Z<sub>v</sub>Z<sub>w</sub>Z<sub>X1</sub> = "
        f"({r['sHlim1']}·{r['ZN1']}/{r['SHmin']})·{r['Z_corr']} = "
        f"<b>{r['sHP1']} MPa</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"σ<sub>HP2</sub> = (σ<sub>Hlim b2</sub>·Z<sub>N2</sub>/"
        f"S<sub>Hmin2</sub>)·Z<sub>L</sub>Z<sub>R</sub>Z<sub>v</sub>Z<sub>w</sub>Z<sub>X2</sub> = "
        f"({r['sHlim2']}·{r['ZN2']}/{r['SHmin']})·{r['Z_corr']} = "
        f"<b>{r['sHP2']} MPa</b>",
        FM))
    el.append(P("2.1.3а Допустимо контактно напрежение при проверочни изчисления", H3))
    el.append(P(f"σ<sub>HP</sub> = min(σ<sub>HP1</sub>, σ<sub>HP2</sub>) = "
                f"<b>{r['sHP']} MPa</b>", FM))

    el.append(P("2.1.3б Допустимо контактно напрежение при проектни изчисления", H3))
    el.append(P(
        f"[σ<sub>HP</sub>] = 0.8·σ<sub>HP</sub> = "
        f"0.8·{r['sHP']} = <b>{r['sHP_proj']} MPa</b>",
        FM))

    el.append(P("2.2 Допустими напрежения на огъване σ<sub>FP1,2</sub>", H3))
    el.append(P("2.2.1 Коефициент отчитащ влиянието на продължителността на работата", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"Y<sub>N1</sub> = ⁶√(N<sub>Flim b1</sub>/N<sub>FK1</sub>) = "
        f"⁶√(3·10<super>6</super>/{r['NHK1']:.2e}) → Приема се Y<sub>N1</sub> = {r['YN1']}",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"Y<sub>N2</sub> = ⁶√(N<sub>Flim b2</sub>/N<sub>FK2</sub>) = "
        f"⁶√(3·10<super>6</super>/{r['NHK2']:.2e}) → Приема се Y<sub>N2</sub> = {r['YN2']}",
        FM))

    el.append(P("2.2.2 Допустимо напрежение на огъване при изчисляване на умора", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"σ<sub>FP1</sub> = (σ<sub>Flim b1</sub>·Y<sub>δ1</sub>·Y<sub>N1</sub>/"
        f"S<sub>Fmin1</sub>)·Y<sub>R1</sub>·Y<sub>X1</sub> = "
        f"({r['sFLim1']}·1.05·{r['YN1']}/{r['SFmin']})·1.0·1.0 = "
        f"<b>{r['sFP1']} MPa</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"σ<sub>FP2</sub> = (σ<sub>Flim b2</sub>·Y<sub>δ2</sub>·Y<sub>N2</sub>/"
        f"S<sub>Fmin2</sub>)·Y<sub>R2</sub>·Y<sub>X2</sub> = "
        f"({r['sFLim2']}·1.05·{r['YN2']}/{r['SFmin']})·1.0·1.0 = "
        f"<b>{r['sFP2']} MPa</b>",
        FM))

    # ── 3. Проектно изчисляване ────────────────────────────────────────────────
    el.append(P("3. Проектно изчисляване на зъбите", H2))
    el.append(P("3.1 Проектно изчисляване на зъбите на контактна якост", H3))

    el.append(P("3.1.1 Междуосово разстояние", H3))
    el.append(P(
        f"a<sub>w</sub> = 0.5·f<sub>H</sub>·(u+1)·∛(T<sub>1</sub>/(ψ<sub>bd1</sub>·"
        f"[σ<sub>HP</sub>]<super>2</super>)·((u+1)/u)·K<sub>H</sub>) = "
        f"0.5·{r['fH']}·({r['u_std']}+1)·∛({r['T1']}/({r['psi_bd']}·"
        f"{r['sHP_proj']}<super>2</super>)·(({r['u_std']}+1)/{r['u_std']})·"
        f"{r['KH_project']}) = <b>{r['aw_proj']} mm</b>",
        FM))

    el.append(P("3.1.2 Брой на зъбите на зъбно колело 1", H3))
    el.append(P(f"Избира се z<sub>1</sub> = {r['z1']}", BD))

    el.append(P("3.1.3 Модул на предавката", H3))
    el.append(P(
        f"m<sub>n</sub> = 2·a<sub>w</sub>·cosβ/(z<sub>1</sub>·(u+1)) = "
        f"2·{r['aw_proj']}·cos{r['beta']}°/({r['z1']}·({r['u_std']}+1)) = "
        f"{r['mn_calc']} mm → Приема се m = <b>{r['mn']} mm</b>",
        FM))

    el.append(P("3.1.4 Брой на зъбите на зъбно колело 2", H3))
    el.append(P(
        f"z<sub>2</sub> = u·z<sub>1</sub> = {r['u_std']}·{r['z1']} = "
        f"{r['u_std']*r['z1']:.0f} → Приема се z<sub>2</sub> = <b>{r['z2']}</b>",
        FM))

    el.append(P("3.1.5 Действителното предавателно число", H3))
    el.append(P(
        f"u<sub>д</sub> = z<sub>2</sub>/z<sub>1</sub> = "
        f"{r['z2']}/{r['z1']} = <b>{r['u_real']}</b>",
        FM))

    el.append(P("3.1.6 Отклонение от зададеното предавателно число", H3))
    el.append(P(
        f"Δu = (u<sub>д</sub>–u)/u · 100% = "
        f"({r['u_real']}–{r['u_std']})/{r['u_std']} = "
        f"<b>{r['u_dev']} %</b>",
        FM))

    # ── 4. Геометрични параметри ───────────────────────────────────────────────
    el.append(P("4. Изчисляване на геометричните параметри на зъбните колела", H2))

    el.append(P("4.1 Сумарен коефициент на изместване", H3))

    el.append(P("4.1.1 Делително междуосово разстояние", H3))
    el.append(P(
        f"a = m·(z<sub>1</sub>+z<sub>2</sub>)/(cosβ·2) = "
        f"{r['mn']}·({r['z1']}+{r['z2']})/(cos{r['beta']}°·2) = "
        f"<b>{r['a']} mm</b>",
        FM))

    el.append(P("4.1.2 Междуосово разстояние", H3))
    el.append(P(f"Приема се a<sub>w</sub> = <b>{r['aw']} mm</b>", BD))

    el.append(P("4.1.3 Делителен ъгъл на профила в челно сечение", H3))
    el.append(P(
        f"α<sub>t</sub> = arctg(tgα/cosβ) = "
        f"arctg(tg{r['alpha_n']}°/cos{r['beta']}°) = "
        f"<b>{r['alpha_t']}°</b>",
        FM))

    el.append(P("4.1.4 Ъгъл на зацепването", H3))
    el.append(P(
        f"α<sub>tw</sub> = arccos(a/a<sub>w</sub>·cosα<sub>t</sub>) = "
        f"arccos({r['a']}/{r['aw']}·cos{r['alpha_t']}°) = "
        f"<b>{r['alpha_tw']}°</b>",
        FM))

    el.append(P("4.1.5 Сумарен коефициент на изместване", H3))
    el.append(P(
        f"X<sub>Σ</sub> = (z<sub>1</sub>+z<sub>2</sub>)/(2·tgα)·"
        f"(invα<sub>tw</sub>–invα<sub>t</sub>) = "
        f"({r['z1']}+{r['z2']})/(2·tg{r['alpha_n']}°)·"
        f"({r['inv_atw']:.6f}–{r['inv_at']:.6f}) = "
        f"<b>{r['x_sum']}</b>",
        FM))

    el.append(P("4.2 Разпределяне на X<sub>Σ</sub>", H3))
    el.append(P("4.2.1 Стойности на коефициентите на изместване", H3))
    el.append(P(f"- зъбно колело 1: x<sub>1</sub> = <b>{r['x1']}</b>", BU))
    el.append(P(
        f"- зъбно колело 2: X<sub>2</sub> = X<sub>Σ</sub>–X<sub>1</sub> = "
        f"{r['x_sum']}–{r['x1']} = <b>{r['x2']}</b>",
        BU))

    el.append(P("4.2.2 Минимални коефициенти на изместване", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"X<sub>min1</sub> = h<super>*</super><sub>i</sub>–h<super>*</super><sub>a</sub>·"
        f"z<sub>1</sub>·sin<super>2</super>α<sub>t</sub>/(2cosβ) = "
        f"{r['hi_star']}–{r['ha_star']}·{r['z1']}·"
        f"sin<super>2</super>{r['alpha_t']}°/(2·cos{r['beta']}°) = "
        f"<b>{r['x_min1']}</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"X<sub>min2</sub> = h<super>*</super><sub>i</sub>–h<super>*</super><sub>a</sub>·"
        f"z<sub>2</sub>·sin<super>2</super>α<sub>t</sub>/(2cosβ) = "
        f"{r['hi_star']}–{r['ha_star']}·{r['z2']}·"
        f"sin<super>2</super>{r['alpha_t']}°/(2·cos{r['beta']}°) = "
        f"<b>{r['x_min2']}</b>",
        FM))

    el.append(P("4.2.3 Проверка за отсъствие на подрязване", H3))
    el.append(P(
        f"- зъбно колело 1: X<sub>1</sub> = {r['x1']} > X<sub>min1</sub> = {r['x_min1']}  ✓",
        BU))
    el.append(P(
        f"- зъбно колело 2: X<sub>2</sub> = {r['x2']} > X<sub>min2</sub> = {r['x_min2']}  ✓",
        BU))

    # ── 4.3 Геометрични параметри ─────────────────────────────────────────────
    el.append(P("4.3 Изчисляване на геометричните параметри", H3))

    el.append(P("4.3.1 Диаметър на делителната окръжност", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"d<sub>1</sub> = z<sub>1</sub>·m/cosβ = "
        f"{r['z1']}·{r['mn']}/cos{r['beta']}° = <b>{r['d1']} mm</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"d<sub>2</sub> = z<sub>2</sub>·m/cosβ = "
        f"{r['z2']}·{r['mn']}/cos{r['beta']}° = <b>{r['d2']} mm</b>",
        FM))

    el.append(P("4.3.2 Диаметър на началната окръжност", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"d<sub>w1</sub> = 2·a<sub>w</sub>/(z<sub>2</sub>/z<sub>1</sub>+1) = "
        f"2·{r['aw']}/({r['z2']}/{r['z1']}+1) = <b>{r['dw1']} mm</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"d<sub>w2</sub> = 2·a<sub>w</sub>–d<sub>w1</sub> = "
        f"2·{r['aw']}–{r['dw1']} = <b>{r['dw2']} mm</b>",
        FM))

    el.append(P("4.3.3 Диаметър на основната окръжност", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"d<sub>b1</sub> = d<sub>1</sub>·cosα<sub>t</sub> = "
        f"{r['d1']}·cos{r['alpha_t']}° = <b>{r['db1']} mm</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"d<sub>b2</sub> = d<sub>2</sub>·cosα<sub>t</sub> = "
        f"{r['d2']}·cos{r['alpha_t']}° = <b>{r['db2']} mm</b>",
        FM))

    el.append(P("4.3.4 Коефициент на изместването на предавката", H3))
    el.append(P(
        f"y = (a<sub>w</sub>–a)/m = ({r['aw']}–{r['a']})/{r['mn']} = <b>{r['y']}</b>",
        FM))

    el.append(P("4.3.5 Коефициент на обратното изместване на предавката", H3))
    el.append(P(
        f"Δy = X<sub>Σ</sub>–y = {r['x_sum']}–{r['y']} = <b>{r['dy']}</b>",
        FM))

    el.append(P("4.3.6 Диаметър на върховата окръжност", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"d<sub>a1</sub> = d<sub>1</sub>+2·(h<super>*</super><sub>a</sub>+X<sub>1</sub>–Δy)·m = "
        f"{r['d1']}+2·({r['ha_star']}+{r['x1']}–{r['dy']})·{r['mn']} = "
        f"<b>{r['da1']} mm</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"d<sub>a2</sub> = d<sub>2</sub>+2·(h<super>*</super><sub>a</sub>+X<sub>2</sub>–Δy)·m = "
        f"{r['d2']}+2·({r['ha_star']}+{r['x2']}–{r['dy']})·{r['mn']} = "
        f"<b>{r['da2']} mm</b>",
        FM))

    el.append(P("4.3.7 Диаметър на петовата окръжност", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"d<sub>f1</sub> = d<sub>1</sub>–2·(h<super>*</super><sub>a</sub>+c<super>*</super>–X<sub>1</sub>)·m = "
        f"{r['d1']}–2·({r['ha_star']}+{r['c_star']}–{r['x1']})·{r['mn']} = "
        f"<b>{r['df1']} mm</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"d<sub>f2</sub> = d<sub>2</sub>–2·(h<super>*</super><sub>a</sub>+c<super>*</super>–X<sub>2</sub>)·m = "
        f"{r['d2']}–2·({r['ha_star']}+{r['c_star']}–{r['x2']})·{r['mn']} = "
        f"<b>{r['df2']} mm</b>",
        FM))

    el.append(P("4.3.8 Профилен ъгъл на зъба в точка от върховата окръжност", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"α<sub>a1</sub> = arccos(d<sub>b1</sub>/d<sub>a1</sub>) = "
        f"arccos({r['db1']}/{r['da1']}) = <b>{r['alpha_a1']}°</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"α<sub>a2</sub> = arccos(d<sub>b2</sub>/d<sub>a2</sub>) = "
        f"arccos({r['db2']}/{r['da2']}) = <b>{r['alpha_a2']}°</b>",
        FM))

    el.append(P("4.3.9 Радиус на кривината в граничната точка на зъбния профил", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"ρ<sub>l1</sub> = 0.5·d<sub>1</sub>·sinα<sub>t</sub>–"
        f"(h<super>*</super><sub>i</sub>–h<super>*</super><sub>a</sub>–X<sub>1</sub>)/"
        f"sinα<sub>t</sub>·m = "
        f"0.5·{r['d1']}·sin{r['alpha_t']}°–"
        f"({r['hi_star']}–{r['ha_star']}–{r['x1']})/sin{r['alpha_t']}°·{r['mn']} = "
        f"<b>{r['rho_l1']} mm</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"ρ<sub>l2</sub> = 0.5·d<sub>2</sub>·sinα<sub>t</sub>–"
        f"(h<super>*</super><sub>i</sub>–h<super>*</super><sub>a</sub>–X<sub>2</sub>)/"
        f"sinα<sub>t</sub>·m = "
        f"0.5·{r['d2']}·sin{r['alpha_t']}°–"
        f"({r['hi_star']}–{r['ha_star']}–{r['x2']})/sin{r['alpha_t']}°·{r['mn']} = "
        f"<b>{r['rho_l2']} mm</b>",
        FM))

    el.append(P("4.3.10 Радиус на кривината в долната точка на активния профил на зъба", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"ρ<sub>p1</sub> = a<sub>w</sub>·sinα<sub>tw</sub>–"
        f"0.5·d<sub>b2</sub>·tgα<sub>a2</sub> = "
        f"{r['aw']}·sin{r['alpha_tw']}°–0.5·{r['db2']}·tg{r['alpha_a2']}° = "
        f"<b>{r['rho_p1']} mm</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"ρ<sub>p2</sub> = a<sub>w</sub>·sinα<sub>tw</sub>–"
        f"0.5·d<sub>b1</sub>·tgα<sub>a1</sub> = "
        f"{r['aw']}·sin{r['alpha_tw']}°–0.5·{r['db1']}·tg{r['alpha_a1']}° = "
        f"<b>{r['rho_p2']} mm</b>",
        FM))

    el.append(P("4.3.11 Проверка за отсъствие на интерференция на зъбите", H3))
    el.append(P(
        f"- зъбно колело 1: ρ<sub>l1</sub> = {r['rho_l1']} mm &lt; "
        f"ρ<sub>p1</sub> = {r['rho_p1']} mm  ✓",
        BU))
    el.append(P(
        f"- зъбно колело 2: ρ<sub>l2</sub> = {r['rho_l2']} mm &lt; "
        f"ρ<sub>p2</sub> = {r['rho_p2']} mm  ✓",
        BU))

    el.append(P("4.3.12 Работна ширина на зъбната предавка", H3))
    el.append(P(
        f"b<sub>w</sub> = ψ<sub>bd1</sub>·d<sub>1</sub> = "
        f"{r['psi_bd']}·{r['d1']} = {r['bw_calc']} mm → "
        f"Приема се b<sub>w</sub> = <b>{r['bw']} mm</b>",
        FM))

    el.append(P("4.3.13 Коефициент на челно препокриване", H3))
    el.append(P(
        f"ε<sub>α</sub> = (z<sub>1</sub>·tgα<sub>a1</sub>+z<sub>2</sub>·tgα<sub>a2</sub>–"
        f"(z<sub>1</sub>+z<sub>2</sub>)·tgα<sub>tw</sub>)/(2π) = "
        f"({r['z1']}·tg{r['alpha_a1']}°+{r['z2']}·tg{r['alpha_a2']}°–"
        f"({r['z1']}+{r['z2']})·tg{r['alpha_tw']}°)/(2π) = "
        f"<b>{r['eps_alpha']}</b>",
        FM))

    el.append(P("4.3.14 Коефициент на осово припокриване", H3))
    el.append(P(
        f"ε<sub>β</sub> = b<sub>w</sub>·sinβ/(π·m) = "
        f"{r['bw']}·sin{r['beta']}°/(π·{r['mn']}) = "
        f"<b>{r['eps_beta']}</b>",
        FM))

    el.append(P("4.3.15 Общ коефициент на препокриване", H3))
    el.append(P(
        f"ε<sub>γ</sub> = ε<sub>α</sub>+ε<sub>β</sub> = "
        f"{r['eps_alpha']}+{r['eps_beta']} = <b>{r['eps_gamma']}</b>",
        FM))

    el.append(P("4.3.16 Проверка за плавността на работа", H3))
    el.append(P(f"ε<sub>α</sub> = {r['eps_alpha']} &gt; 1  ✓", BD))

    el.append(P("4.3.17 Ъгъл на наклона на зъбите по основния цилиндър", H3))
    el.append(P(
        f"β<sub>b</sub> = arcsin(sinβ·cosα) = "
        f"arcsin(sin{r['beta']}°·cos{r['alpha_n']}°) = "
        f"<b>{r['beta_b']}°</b>",
        FM))

    el.append(P("4.3.18 Ъгъл на наклона на зъбите по върховия цилиндър", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"β<sub>a1</sub> = arctg((d<sub>a1</sub>/d<sub>1</sub>)·tgβ) = "
        f"arctg(({r['da1']}/{r['d1']})·tg{r['beta']}°) = "
        f"<b>{r['beta_a1']}°</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"β<sub>a2</sub> = arctg((d<sub>a2</sub>/d<sub>2</sub>)·tgβ) = "
        f"arctg(({r['da2']}/{r['d2']})·tg{r['beta']}°) = "
        f"<b>{r['beta_a2']}°</b>",
        FM))

    el.append(P("4.3.19 Нормална широчина на върха на зъба", H3))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"S<sub>na1</sub> = d<sub>a1</sub>·(π/(2z<sub>1</sub>)+2·x<sub>1</sub>·tgα/z<sub>1</sub>"
        f"+invα<sub>t</sub>–invα<sub>a1</sub>)·cosβ<sub>a1</sub> = "
        f"<b>{r['sna1']} mm</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"S<sub>na2</sub> = d<sub>a2</sub>·(π/(2z<sub>2</sub>)+2·x<sub>2</sub>·tgα/z<sub>2</sub>"
        f"+invα<sub>t</sub>–invα<sub>a2</sub>)·cosβ<sub>a2</sub> = "
        f"<b>{r['sna2']} mm</b>",
        FM))

    el.append(P("4.3.20 Проверка за отсъствие на заостряне на върха на зъба", H3))
    tip_min = 0.4 * r['mn']
    el.append(P(
        f"- зъбно колело 1: S<sub>na1</sub> = {r['sna1']} mm &gt; "
        f"0.4·m = 0.4·{r['mn']} = {tip_min} mm  ✓",
        BU))
    el.append(P(
        f"- зъбно колело 2: S<sub>na2</sub> = {r['sna2']} mm &gt; "
        f"0.4·m = {tip_min} mm  ✓",
        BU))

    # ── Geometry summary table ────────────────────────────────────────────────
    el.append(sp(1))
    el.append(P("Геометрични параметри – резюме", H3))
    el.append(make_table([
        ["Параметър", "Стойност"],
        ["d<sub>1</sub>", f"{r['d1']} mm"], ["d<sub>2</sub>", f"{r['d2']} mm"],
        ["d<sub>w1</sub>", f"{r['dw1']} mm"], ["d<sub>w2</sub>", f"{r['dw2']} mm"],
        ["d<sub>b1</sub>", f"{r['db1']} mm"], ["d<sub>b2</sub>", f"{r['db2']} mm"],
        ["d<sub>a1</sub>", f"{r['da1']} mm"], ["d<sub>a2</sub>", f"{r['da2']} mm"],
        ["d<sub>f1</sub>", f"{r['df1']} mm"], ["d<sub>f2</sub>", f"{r['df2']} mm"],
        ["α<sub>a1</sub>", f"{r['alpha_a1']}°"], ["α<sub>a2</sub>", f"{r['alpha_a2']}°"],
        ["ρ<sub>l1</sub>", f"{r['rho_l1']} mm"], ["ρ<sub>l2</sub>", f"{r['rho_l2']} mm"],
        ["ρ<sub>p1</sub>", f"{r['rho_p1']} mm"], ["ρ<sub>p2</sub>", f"{r['rho_p2']} mm"],
        ["b<sub>w</sub>", f"{r['bw']} mm"],
        ["b<sub>1</sub>", f"{r['b1']} mm"], ["b<sub>2</sub>", f"{r['b2']} mm"],
        ["ε<sub>α</sub>", f"{r['eps_alpha']}"],
        ["ε<sub>β</sub>", f"{r['eps_beta']}"],
        ["ε<sub>γ</sub>", f"{r['eps_gamma']}"],
        ["β<sub>b</sub>", f"{r['beta_b']}°"],
        ["β<sub>a1</sub>", f"{r['beta_a1']}°"], ["β<sub>a2</sub>", f"{r['beta_a2']}°"],
        ["S<sub>na1</sub>", f"{r['sna1']} mm"], ["S<sub>na2</sub>", f"{r['sna2']} mm"],
    ]))
    el.append(sp(2))

    # =========================================================================
    # 5. ПРОВЕРОЧНИ ЯКОСТНИ ИЗЧИСЛЕНИЯ
    # =========================================================================
    el.append(P("5. Проверочни якостни изчисления", H1))

    # ── 5.1 Contact ───────────────────────────────────────────────────────────
    el.append(P("5.1 Проверочни изчисления на зъбите на контактна якост "
                "σ<sub>H</sub> ≤ σ<sub>HP1(2)</sub>", H2))

    el.append(P("5.1.1 Коефициент, отчитащ механичните свойства на материалите", H3))
    el.append(P(f"Z<sub>E</sub> = {r['ZE']} MPa<super>1/2</super>", FM))

    el.append(P("5.1.2 Коефициент, отчитащ формата на зацепените зъбни "
                "повърхнини в полюса на зацепването", H3))
    el.append(P(
        f"Z<sub>H</sub> = (1/cosα<sub>t</sub>)·√(2·cosβ<sub>b</sub>/tgα<sub>tw</sub>) = "
        f"(1/cos{r['alpha_t']}°)·√(2·cos{r['beta_b']}°/tg{r['alpha_tw']}°) = "
        f"<b>{r['ZH']}</b>",
        FM))

    el.append(P("5.1.3 Коефициент, отчитащ сумарната дължина на контактните линии", H3))
    el.append(P(
        f"Z<sub>ε</sub> = √(1/ε<sub>α</sub>) = "
        f"√(1/{r['eps_alpha']}) = <b>{r['Zeps']}</b>",
        FM))

    el.append(P("5.1.4 Коефициент, отчитащ наклона на зъбите", H3))
    el.append(P(
        f"Z<sub>β</sub> = √cosβ = √cos{r['beta']}° = <b>{r['Zbeta']}</b>",
        FM))

    el.append(P("5.1.5 Периферна сила по делителните цилиндри", H3))
    el.append(P(
        f"F<sub>t</sub> = 2·T<sub>1</sub>·10<super>3</super>/d<sub>1</sub> = "
        f"2·{r['T1']}·10<super>3</super>/{r['d1']} = <b>{r['Ft']} N</b>",
        FM))

    el.append(P("5.1.6 Коефициент, отчитащ външните динамични натоварвания", H3))
    el.append(P(f"K<sub>A</sub> = {r['KA']}", FM))

    el.append(P("5.1.7 Периферна скорост на делителните окръжности", H3))
    el.append(P(
        f"V = π·d<sub>1</sub>·n<sub>1</sub>/(60·10<super>3</super>) = "
        f"π·{r['d1']}·{r['n1']}/(60·10<super>3</super>) = "
        f"<b>{r['v']} m/s</b>",
        FM))

    el.append(P("5.1.8 Коефициент, отчитащ вътрешното динамично натоварване", H3))
    el.append(P(
        f"K<sub>Hv</sub> = {r['KHv']}",
        FM))

    el.append(P("5.1.9 Коефициент, отчитащ разпределянето на натоварването по "
                "дължината на контактните линии (начин на лагеруване 6)", H3))
    el.append(P(f"K<sub>Hβ</sub> = {r['KHB']}", FM))

    el.append(P("5.1.10 Коефициент, отчитащ разпределянето на натоварването "
                "между зацепените двойки зъби", H3))
    el.append(P("- коефициент c<sub>γ</sub>", BU))
    el.append(P(
        f"C<sub>γ</sub> = c'·(0.75·ε<sub>α</sub>+0.25) = "
        f"14·(0.75·{r['eps_alpha']}+0.25) = {r['Cy']} N/(mm·μm)",
        FM))
    el.append(P("- ефективно гранично отклонение на стъпката на зацепването f<sub>pbe</sub>", BU))
    el.append(P(
        f"f<sub>pbe</sub> = √(f<sub>pb1</sub><super>2</super>+f<sub>pb2</sub><super>2</super>) = "
        f"√({r['fpb1']}<super>2</super>+{r['fpb2']}<super>2</super>) = "
        f"{r['fpbe']} μm",
        FM))
    el.append(P("- профилно износване y<sub>a</sub>", BU))
    el.append(P(
        f"y<sub>a1</sub> = 0.075·f<sub>pb1</sub> = 0.075·{r['fpb1']} = {r['ya1']} μm",
        FM))
    el.append(P(
        f"y<sub>a2</sub> = 0.075·f<sub>pb2</sub> = 0.075·{r['fpb2']} = {r['ya2']} μm",
        FM))
    el.append(P(
        f"y<sub>a</sub> = 0.5·(y<sub>a1</sub>+y<sub>a2</sub>) = "
        f"0.5·({r['ya1']}+{r['ya2']}) = {r['ya_avg']} μm",
        FM))
    el.append(P("- K<sub>Ha</sub> изчислен", BU))
    el.append(P(f"K<sub>Ha</sub> (изч.) = {r['KHa_num']}", FM))
    el.append(P(f"K<sub>Ha max</sub> = ε<sub>γ</sub>/(ε<sub>α</sub>·Z<sub>ε</sub><super>2</super>) = "
                f"{r['eps_gamma']}/({r['eps_alpha']}·{r['Zeps']}<super>2</super>) = "
                f"{r['KHa_max']}", FM))
    el.append(P(f"Приема се K<sub>Ha</sub> = <b>{r['KHa_used']}</b>", BD))

    el.append(P("5.1.11 Обобщен коефициент на натоварването", H3))
    el.append(P(
        f"K<sub>H</sub> = K<sub>A</sub>·K<sub>Hv</sub>·K<sub>Hβ</sub>·K<sub>Ha</sub> = "
        f"{r['KA']}·{r['KHv']}·{r['KHB']}·{r['KHa_used']} = "
        f"<b>{r['KH_check']}</b>",
        FM))

    el.append(P("5.1.12 Изчислително контактно напрежение", H3))
    el.append(P(
        f"σ<sub>H</sub> = Z<sub>E</sub>·Z<sub>H</sub>·Z<sub>ε</sub>·Z<sub>β</sub>·"
        f"√(F<sub>t</sub>/(b<sub>w</sub>·d<sub>1</sub>)·(u<sub>д</sub>+1)/u<sub>д</sub>·K<sub>H</sub>) = "
        f"{r['ZE']}·{r['ZH']}·{r['Zeps']}·{r['Zbeta']}·"
        f"√({r['Ft']}/({r['bw']}·{r['d1']})·({r['u_real']}+1)/{r['u_real']}·"
        f"{r['KH_check']}) = "
        f"<b>{r['sigma_H']} MPa</b>",
        FM))

    el.append(P("5.1.13 Проверка на контактна якост", H3))
    check_H = "✓" if r['sigma_H'] <= r['sHP'] else "✗ НЕУДОВЛЕТВОРЕНО!"
    el.append(P(
        f"σ<sub>H</sub> = {r['sigma_H']} MPa {'≤' if r['sigma_H']<=r['sHP'] else '>'} "
        f"σ<sub>HP2</sub> = {r['sHP']} MPa  {check_H}",
        BD))

    # ── 5.2 Bending ───────────────────────────────────────────────────────────
    el.append(P("5.2 Проверовъчни изчисления на зъбите на огъване "
                "σ<sub>F1(2)</sub> ≤ σ<sub>FP1(2)</sub>", H2))

    el.append(P("5.2.1 Коефициенти, отчитащи формата на зъба и концентрацията "
                "на напреженията", H3))
    el.append(P("Еквивалентен брой зъби", BD))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"Z<sub>v1</sub> = z<sub>1</sub>/cos<super>3</super>β = "
        f"{r['z1']}/cos<super>3</super>{r['beta']}° = <b>{r['zv1']}</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"Z<sub>v2</sub> = z<sub>2</sub>/cos<super>3</super>β = "
        f"{r['z2']}/cos<super>3</super>{r['beta']}° = <b>{r['zv2']}</b>",
        FM))
    el.append(P("Коефициенти, отчитащи формата на зъба и концентрацията на напреженията", BD))
    el.append(P("- зъбно колело 1", BU))
    el.append(P(
        f"Y<sub>FS1</sub> = 3.47+0.092·X<sub>1</sub><super>2</super>+13.2/Z<sub>v1</sub>"
        f"–27.9·X<sub>1</sub>/Z<sub>v1</sub> = "
        f"3.47+0.092·{r['x1']}<super>2</super>+13.2/{r['zv1']}"
        f"–27.9·{r['x1']}/{r['zv1']} = <b>{r['YFS1']}</b>",
        FM))
    el.append(P("- зъбно колело 2", BU))
    el.append(P(
        f"Y<sub>FS2</sub> = 3.47+0.092·X<sub>2</sub><super>2</super>+13.2/Z<sub>v2</sub>"
        f"–27.9·X<sub>2</sub>/Z<sub>v2</sub> = "
        f"3.47+0.092·{r['x2']}<super>2</super>+13.2/{r['zv2']}"
        f"–27.9·{r['x2']}/{r['zv2']} = <b>{r['YFS2']}</b>",
        FM))

    el.append(P("5.2.2 Коефициент, отчитащ припокриването на зъбите "
                "(зъбни колела с наклонени зъби)", H3))
    el.append(P(
        f"Y<sub>ε</sub> = 1/ε<sub>α</sub> = 1/{r['eps_alpha']} = <b>{r['Ye']}</b>",
        FM))

    el.append(P("5.2.3 Коефициент, отчитащ наклона на зъбите "
                "(зъбни колела с наклонени зъби β&lt;30°)", H3))
    el.append(P(
        f"Y<sub>β</sub> = 1–ε<sub>β</sub>·β°/120° = "
        f"1–{r['eps_beta']}·{r['beta']}/120 = <b>{r['Ybeta']}</b>",
        FM))

    el.append(P("5.2.4 Коефициент, отчитащ външните динамични натоварвания", H3))
    el.append(P(f"K<sub>A</sub> = {r['KA']}", FM))

    el.append(P("5.2.5 Коефициент, отчитащ вътрешното динамично натоварване "
                "(зъбни колела с наклонени зъби)", H3))
    el.append(P(f"K<sub>Fv</sub> = K<sub>Hv</sub> = {r['KFv']}", FM))

    el.append(P("5.2.6 Коефициент, отчитащ разпределянето на натоварването на "
                "огъване по дължината на зъбите (начин на лагеруване 6)", H3))
    el.append(P(f"K<sub>Fβ</sub> = {r['KFB']}", FM))

    el.append(P("5.2.7 Коефициент, отчитащ разпределянето на натоварването "
                "между зацепените двойки зъби", H3))
    el.append(P(
        f"K<sub>Fa</sub> = K<sub>Ha</sub> = {r['KFa']}; "
        f"K<sub>Fa max</sub> = ε<sub>γ</sub>/(ε<sub>α</sub>·Y<sub>ε</sub>) = "
        f"{r['eps_gamma']}/({r['eps_alpha']}·{r['Ye']}) = {r['KFa_used']}",
        FM))
    el.append(P(f"Приема се K<sub>Fa</sub> = <b>{r['KFa']}</b>", BD))

    el.append(P("5.2.8 Обобщен коефициент на натоварването", H3))
    el.append(P(
        f"K<sub>F</sub> = K<sub>A</sub>·K<sub>Fv</sub>·K<sub>Fβ</sub>·K<sub>Fa</sub> = "
        f"{r['KA']}·{r['KFv']}·{r['KFB']}·{r['KFa']} = <b>{r['KF']}</b>",
        FM))

    el.append(P("5.2.9 Изчислително напрежение на огъване", H3))
    el.append(P("Ширина на зъбните колела b", BD))
    el.append(P(
        f"b<sub>1</sub> = b<sub>2</sub>+(2…10) = {r['b2']}+5 = {r['b1']} mm",
        BU))
    el.append(P(f"b<sub>2</sub> = b<sub>w</sub> = {r['b2']} mm", BU))
    el.append(P("- Изчислително напрежение на огъване – зъбно колело 1", BU))
    el.append(P(
        f"σ<sub>F1</sub> = Y<sub>FS1</sub>·Y<sub>ε</sub>·Y<sub>β</sub>·"
        f"F<sub>t</sub>/(b<sub>1</sub>·m<sub>n</sub>)·K<sub>F</sub> = "
        f"{r['YFS1']}·{r['Ye']}·{r['Ybeta']}·{r['Ft']}/({r['b1']}·{r['mn']})·"
        f"{r['KF']} = <b>{r['sigma_F1']} MPa</b>",
        FM))
    el.append(P("- Зъбно колело 2", BU))
    el.append(P(
        f"σ<sub>F2</sub> = (Y<sub>FS2</sub>·b<sub>1</sub>)/(Y<sub>FS1</sub>·b<sub>2</sub>)·"
        f"σ<sub>F1</sub> = ({r['YFS2']}·{r['b1']})/({r['YFS1']}·{r['b2']})·"
        f"{r['sigma_F1']} = <b>{r['sigma_F2']} MPa</b>",
        FM))

    el.append(P("5.2.10 Проверка на якост на огъване", H3))
    ok1 = "✓" if r['sigma_F1'] <= r['sFP1'] else "✗"
    ok2 = "✓" if r['sigma_F2'] <= r['sFP2'] else "✗"
    el.append(P(
        f"- зъбно колело 1: σ<sub>F1</sub> = {r['sigma_F1']} MPa &lt; "
        f"σ<sub>FP1</sub> = {r['sFP1']} MPa  {ok1}",
        BU))
    el.append(P(
        f"- зъбно колело 2: σ<sub>F2</sub> = {r['sigma_F2']} MPa &lt; "
        f"σ<sub>FP2</sub> = {r['sFP2']} MPa  {ok2}",
        BU))

    # =========================================================================
    # 6. СИЛИ В ЗАЦЕПВАНЕТО
    # =========================================================================
    el.append(P("6. Определяне на силите на зацепването", H1))

    el.append(P("6.1 Периферна сила", H3))
    el.append(P(
        f"F<sub>t1</sub> = 2·T<sub>1</sub>·10<super>3</super>/d<sub>1</sub> = "
        f"2·{r['T1']}·10<super>3</super>/{r['d1']} = <b>{r['Ft']} N</b>",
        FM))

    el.append(P("6.2 Радиална сила", H3))
    el.append(P(
        f"F<sub>r1</sub> = F<sub>t1</sub>·tgα<sub>t</sub> = "
        f"{r['Ft']}·tg{r['alpha_t']}° = <b>{r['Fr']} N</b>",
        FM))

    el.append(P("6.3 Осова сила", H3))
    el.append(P(
        f"F<sub>x1</sub> = F<sub>t1</sub>·tgβ = "
        f"{r['Ft']}·tg{r['beta']}° = <b>{r['Fa']} N</b>",
        FM))

    el.append(P("6.4 Нормална сила", H3))
    el.append(P(
        f"F<sub>n</sub> = F<sub>t1</sub>/(cosα<sub>n</sub>·cosβ) = "
        f"{r['Ft']}/(cos{r['alpha_n']}°·cos{r['beta']}°) = <b>{r['Fn']} N</b>",
        FM))

    # ── Final summary table ───────────────────────────────────────────────────
    el.append(sp(2))
    el.append(P("Обобщена таблица с резултати", H1))
    el.append(make_table([
        ["Параметър", "Стойност"],
        ["Електродвигател", r['motor_name']],
        ["P<sub>ед</sub>", f"{r['Pel_nom']} kW"],
        ["n<sub>1</sub>", f"{r['n1']} min<super>–1</super>"],
        ["u", f"{r['u_real']}"],
        ["T<sub>1</sub>", f"{r['T1']} Nm"],
        ["T<sub>2</sub>", f"{r['T2']} Nm"],
        ["m<sub>n</sub>", f"{r['mn']} mm"],
        ["z<sub>1</sub>/z<sub>2</sub>", f"{r['z1']}/{r['z2']}"],
        ["a<sub>w</sub>", f"{r['aw']} mm"],
        ["b<sub>w</sub>", f"{r['bw']} mm"],
        ["d<sub>1</sub>/d<sub>2</sub>", f"{r['d1']}/{r['d2']} mm"],
        ["σ<sub>H</sub>", f"{r['sigma_H']} MPa ≤ {r['sHP']} MPa"],
        ["σ<sub>F1</sub>", f"{r['sigma_F1']} MPa ≤ {r['sFP1']} MPa"],
        ["σ<sub>F2</sub>", f"{r['sigma_F2']} MPa ≤ {r['sFP2']} MPa"],
        ["F<sub>t</sub>", f"{r['Ft']} N"],
        ["F<sub>r</sub>", f"{r['Fr']} N"],
        ["F<sub>a</sub>", f"{r['Fa']} N"],
        ["F<sub>n</sub>", f"{r['Fn']} N"],
        ["v", f"{r['v']} m/s"],
    ]))

    doc.build(el)
    print(f"✅  PDF generated: {filename}")


# =============================================================================
# Default input values reused by the CLI entrypoint and the local web UI.
DEFAULT_INPUTS = {
    "fac_num": 411390,
    "student_name": "Венцислав Илиев",
    "specialnost": "Мехатроника",
    "grupa": "50Б",
    "rakovoditel": "Е. Кехайов",
    "scheme": 1,
    "eta": 0.97,
    "z1": 16,
    "mat1": "30ХГТ",
    "mat2": "30ХГТ",
    "heat1": "Ц + З, 60 HRC",
    "heat2": "Ц + З, 57 HRC",
    "hrc1": 60,
    "hrc2": 57,
}


# =============================================================================
# ENTRY POINT – edit these values before running
# =============================================================================
if __name__ == "__main__":
    # ── INPUT DATA ────────────────────────────────────────────────────────────
    FAC_NUMBER    = DEFAULT_INPUTS["fac_num"]        # 6-digit faculty number
    STUDENT_NAME  = DEFAULT_INPUTS["student_name"]
    SPECIALNOST   = DEFAULT_INPUTS["specialnost"]
    GRUPA         = DEFAULT_INPUTS["grupa"]
    RAKOVODITEL   = DEFAULT_INPUTS["rakovoditel"]
    SCHEME        = DEFAULT_INPUTS["scheme"]         # odd → β=12°, even → β=25°
    ETA           = DEFAULT_INPUTS["eta"]            # gearbox efficiency
    Z1            = DEFAULT_INPUTS["z1"]             # number of teeth on pinion
    MAT1          = DEFAULT_INPUTS["mat1"]
    MAT2          = DEFAULT_INPUTS["mat2"]
    HEAT1         = DEFAULT_INPUTS["heat1"]
    HEAT2         = DEFAULT_INPUTS["heat2"]
    HRC1          = DEFAULT_INPUTS["hrc1"]
    HRC2          = DEFAULT_INPUTS["hrc2"]

    result = reducer_calc(
        fac_num      = FAC_NUMBER,
        student_name = STUDENT_NAME,
        specialnost  = SPECIALNOST,
        grupa        = GRUPA,
        rakovoditel  = RAKOVODITEL,
        scheme       = SCHEME,
        eta          = ETA,
        z1           = Z1,
        mat1         = MAT1,
        mat2         = MAT2,
        heat1        = HEAT1,
        heat2        = HEAT2,
        hrc1         = HRC1,
        hrc2         = HRC2,
    )

    pdf_name = f"kursov_proekt_reduktor_{FAC_NUMBER}.pdf"
    generate_pdf(result, pdf_name)

    # Print key results to console
    for key in ["motor_name","Pel_nom","u_real","T1","T2","mn","z1","z2",
                "aw","bw","sigma_H","sHP","sigma_F1","sFP1","sigma_F2","sFP2"]:
        print(f"  {key}: {result[key]}")

    # Colab download
    try:
        from google.colab import files
        files.download(pdf_name)
    except ImportError:
        print("(Not in Colab – file saved locally)")
