# Lab 05 — Validation (JFET Analyzer)

ตรวจด้วยการรันโปรแกรมจริง (`python -m src.main ...`) บนเครื่อง แล้วเทียบกับการคำนวณมือจากสมการ Shockley / self-bias
หน่วยที่ใช้ตลอด: `mA`, `kOhm`, `V` (`mA * kOhm = V`)

## วิธีรันที่ใช้บันทึกผล

```powershell
.\.venv\Scripts\python.exe -m src.main
.\.venv\Scripts\python.exe -m src.main --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1 --no-plot
.\.venv\Scripts\python.exe -m src.main --idss 8 --vp 4 --vdd 15 --rd 2 --rs 1 --no-plot
```

## Hand Calculation (อ้างอิง)

### Transfer (J3) — Shockley

สูตร: `ID = IDSS * (1 - VGS/VP)^2` (ใช้เมื่อ `VP <= VGS <= 0`)

แทนค่า: `IDSS=8 mA, VP=-4 V, VGS=-2 V`

- `1 - VGS/VP = 1 - (-2 / -4) = 1 - 0.5 = 0.5`
- `ID = 8 * (0.5)^2 = 8 * 0.25 = 2.0 mA`

### Self-Bias (J4) — Q-point + physical root

สูตร: `VGS = -ID*RS`, `ID = IDSS*(1 - VGS/VP)^2`, `VDS = VDD - ID*(RD+RS)`

แทนค่า: `VDD=15 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V`

- `VGS = -ID*RS = -ID`
- `ID = 8*(1 - (-ID)/(-4))^2 = 8*(1 - ID/4)^2`
- ให้ `x = ID/4` => `4x = 8*(1-x)^2` => `2x^2 - 5x + 2 = 0`
- `(2x - 1)(x - 2) = 0` => `x=0.5` หรือ `x=2`
- แปลงกลับ: `ID=2 mA` (`VGS=-2 V`, อยู่ในช่วง `-4 <= VGS <= 0`) หรือ `ID=8 mA` (`VGS=-8 V`, ผิดเพราะ `< VP`)
- **เลือก physical root:** `IDQ=2 mA, VGSQ=-2 V`
- `VS = IDQ*RS = 2*1 = 2 V`
- `VD = VDD - IDQ*RD = 15 - 2*2 = 11 V`
- `VDS = VD - VS = 9 V` (หรือ `VDD-IDQ*(RD+RS)=15-2*3=9 V`)
- ตรวจ saturation: `VGS - VP = -2 - (-4) = 2 V`, ต้องได้ `VDS >= 2 V` => `9 >= 2` ผ่าน

### Self-Bias (J5) — boundary / model warning

เปลี่ยนเฉพาะ `VDD=6 V` (พารามิเตอร์อื่นเหมือน J4): สมการ self-bias ให้ `IDQ=2 mA, VGSQ=-2 V` เหมือนเดิม
- `VDS = VDD - IDQ*(RD+RS) = 6 - 2*3 = 0 V`
- เงื่อนไข saturation: `VDS >= VGS-VP` => `0 >= 2` **ไม่ผ่าน** จึงต้องเตือน `MODEL_NOT_APPLICABLE`

## Test Cases

| Case | Input | Expected (hand/reference) | Observed (program) | PASS/FAIL |
|---|---|---|---|---|
| J1 Transfer @ VGS=0 | `IDSS=8 mA, VP=-4 V, VGS=0 V` | `ID = 8.000 mA` (ACTIVE) | `VGS=0 V -> ID=8 mA, Region=ACTIVE` | PASS |
| J2 Cutoff @ VGS=VP | `IDSS=8 mA, VP=-4 V, VGS=-4 V` | `ID = 0.000 mA` (CUTOFF) | `VGS=-4 V -> ID=0 mA, Region=CUTOFF` | PASS |
| J3 Transfer @ VGS=-2V | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID = 2.000 mA` (ACTIVE) | `VGS=-2 V -> ID=2 mA, Region=ACTIVE` | PASS |
| J4 Self-bias normal | `VDD=15 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V` | `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V`, status VALID_SATURATION (`VDS >= VGS-VP` คือ `9 >= 2`) | `IDQ=2.0000 mA, VGSQ=-2.0000 V, VDSQ=9.0000 V, Status=VALID_SATURATION`, message OK | PASS |
| J5 Low VDD (model limit) | `VDD=6 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V` | `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=0.000 V` แต่ `VDS < VGS-VP` (`0 < 2`) => ต้องเตือน MODEL_NOT_APPLICABLE | `IDQ=2.0000 mA, VGSQ=-2.0000 V, VDSQ=0.0000 V, Status=MODEL_NOT_APPLICABLE`, warning แสดง `VDS = 0 V < VGS-VP = 2 V` | PASS |
| J6 Invalid input | `IDSS=8 mA, VP=+4 V` (invalid for N-channel) | ต้อง reject ด้วย error ชัดเจน ไม่คำนวณผลต่อ | `INPUT ERROR: VP must be < 0 V for an N-channel JFET (use VGS(off), e.g. -4 V)` | PASS |

## Notes / Limitations

- แบบจำลองนี้เป็น DC ideal Shockley สำหรับ N-channel JFET เท่านั้น ไม่รวมผล temperature, device variation, breakdown, AC/signal behavior
- Self-bias solver ใช้ bisection ในช่วง `VP <= VGS <= 0` จึงไม่เลือก root ผิดช่วงโดยอัตโนมัติ
- กรณี `VDS < VGS-VP` โปรแกรมตั้งใจรายงาน warning (`MODEL_NOT_APPLICABLE`) แทนการรายงาน Q-point ว่าใช้งานได้
- ผลลัพธ์นี้เป็นผลจากการรันโปรแกรมจริงร่วมกับการคำนวณมือของผู้จัดทำ ควรตรวจทบทวนอีกครั้งก่อนส่งงาน
