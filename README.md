# JFET Analyzer (Lab 05)

โปรแกรม Python สำหรับวิเคราะห์ **N-channel JFET (DC)** ตามแบบจำลอง Shockley:
- พล็อต **Transfer Characteristic** (`ID` vs `VGS`)
- หาจุดทำงาน **Q-point** ของวงจร **Self-Bias**
- ตรวจ input/หน่วย/ช่วงการใช้งานของโมเดล และแจ้งเตือนเมื่อผลไม่น่าเชื่อถือ

> Lab 05 (2/2569): 1 คน = 1 โครงงาน = 1 GitHub repository แยกจากงาน BJT เดิม  
> Scope: N-channel JFET DC เท่านั้น (ไม่รวม MOSFET, AC analysis, SPICE, Web UI)

## Requirements

- Python 3.10+ (ทดสอบด้วย Python 3.15)
- `matplotlib` (สำหรับพล็อตกราฟ)

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install matplotlib
```

(บน macOS/Linux ใช้ `source .venv/bin/activate` และคำสั่ง `python3` ตามเครื่อง)

## Run

รันเคสตัวอย่างเริ่มต้น (J4: `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V`):

```powershell
.\.venv\Scripts\python.exe -m src.main
```

หรือกำหนดค่าเอง:

```powershell
.\.venv\Scripts\python.exe -m src.main --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
```

เคสเตือนนอกช่วง saturation (J5, เปลี่ยน `VDD` เป็น 6 V):

```powershell
.\.venv\Scripts\python.exe -m src.main --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1 --no-plot
```

เคส input ไม่ถูกต้อง (J6, `VP` ต้องเป็นค่าลบสำหรับ N-channel):

```powershell
.\.venv\Scripts\python.exe -m src.main --idss 8 --vp 4 --vdd 15 --rd 2 --rs 1 --no-plot
```

ตัวเลือก CLI:

| Option | ความหมาย | หน่วย | ค่าเริ่มต้น |
|---|---|---:|---:|
| `--idss` | Drain current at `VGS=0` | mA | `8` |
| `--vp` | Pinch-off / `VGS(off)` (N-channel ต้อง < 0) | V | `-4` |
| `--vdd` | Supply voltage | V | `15` |
| `--rd` | Drain resistor | kΩ | `2` |
| `--rs` | Source resistor | kΩ | `1` |
| `--out` | ไฟล์กราฟผลลัพธ์ | - | `outputs/transfer_curve.png` |
| `--no-plot` | ไม่สร้างกราฟ | - | off |

## Example Output (J4, default)

```text
=== Transfer Characteristic (Shockley) ===
Input: IDSS = 8 mA, VP = -4 V, sweep VGS: -4 V to 0 V
Model: ID = IDSS * (1 - VGS/VP)^2   (valid when VP <= VGS <= 0)

   VGS (V)      ID (mA)     Region
------------------------------------
         0            8     ACTIVE
        -2            2     ACTIVE
        -4            0     CUTOFF

=== Self-Bias Q-Point ===
Input: VDD=15 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V
Equations: VGS = -ID*RS,  VDS = VDD - ID*(RD+RS),  saturation needs VDS >= VGS-VP
IDQ  =   2.0000 mA
VGSQ =  -2.0000 V
VDSQ =   9.0000 V
VD   =  11.0000 V
VS   =   2.0000 V
Status: VALID_SATURATION
OK: physical root found (VP <= VGS <= 0) and VDS >= VGS-VP.

Saved transfer curve plot: outputs\transfer_curve.png
```

## Output Files

- `outputs/transfer_curve.png` — กราฟ Transfer Characteristic (`VGS` บนแกน X, `ID` บนแกน Y) พร้อมหน่วย

## Project Layout

```text
jfet-analyzer/
├── README.md
├── .gitignore
├── docs/
│   ├── ideas.md          # Before AI + AI review
│   ├── design.md         # Requirements, contract, architecture, approval
│   └── validation.md     # Hand calc + J1-J6 verification
├── outputs/
│   └── transfer_curve.png
└── src/
    ├── __init__.py
    ├── jfet_model.py     # Shockley model + transfer curve + validation
    ├── self_bias.py      # Bisection self-bias solver + saturation check
    └── main.py           # CLI / demo runner / plot
```

## Engineering Notes / Limitations

- ใช้แบบจำลอง **DC Shockley ideal** สำหรับ **N-channel JFET** เท่านั้น
- หน่วยที่ใช้ทั้งระบบ: `mA, kΩ, V` (`mA * kΩ = V`)
- ช่วงโมเดล transfer: `VP <= VGS <= 0` (`VGS > 0` และกรณี `VP >= 0` จะถูก reject)
- Self-bias solver ใช้ **bisection** ในช่วง `VP <= VGS <= 0` เพื่อให้ได้ root ที่อยู่ในช่วงฟิสิกส์ (ไม่เลือก root กำลังสองมั่ว)
- โปรแกรมตรวจเงื่อนไข saturation: `VDS >= VGS - VP` ถ้าไม่ผ่านจะรายงาน `MODEL_NOT_APPLICABLE` พร้อม warning (ไม่รายงานว่า valid)
- นอกขอบเขต: P-channel, MOSFET, AC small-signal, temperature effect, device tolerance, breakdown, SPICE, GUI/Web

## Validation

ดูตารางตรวจ J1–J6 และการคำนวณมือได้ที่ [`docs/validation.md`](docs/validation.md)

## Git / Submission

สร้าง GitHub repository ใหม่ (ว่าง) แล้ว push จากเครื่องนี้:

```powershell
git remote add origin https://github.com/GTThanakrit/<your-jfet-analyzer-repo>.git
git push -u origin main
git rev-parse HEAD
```

ส่งใน Moodle: Repository URL + Commit SHA + (ถ้าระบบมีให้แนบ) `README.md`, `docs/design.md`, `docs/validation.md`
