# Lab 05 — JFET Analyzer Design

Design reviewed and approved by me.  
เหตุผลที่อนุมัติ: โครงสร้างนี้เล็กพอสำหรับทำจบในคาบเดียว แยกโมดูลคำนวณออกจาก CLI ชัดเจน ตรวจหน่วย/ช่วงก่อนคำนวณ และบังคับให้ตรวจ physical root กับเงื่อนไข saturation ก่อนรายงานผล

## Problem Statement

นักศึกษาวิศวกรรมไฟฟ้าที่เรียน JFET DC bias ต้องการโปรแกรม Python ขนาดเล็กสำหรับคำนวณและแสดงกราฟ Transfer Characteristic ของ N-channel JFET รวมถึงหาจุดทำงาน Q-point ของวงจร self-bias จากค่าที่ป้อนเองได้ เพื่อเปรียบเทียบกับการคำนวณมือและเห็นผลกระทบเมื่อค่าพารามิเตอร์เปลี่ยน โดยโปรแกรมต้องแสดงหน่วยและเตือนเมื่อผลอยู่นอกขอบเขตแบบจำลอง

## Scope

**In scope (Lab 5):** N-channel JFET 1 ตัว, DC transfer characteristic (Shockley), DC self-bias, CLI + matplotlib plot, input validation, operating-region warning, validation cases

**Out of scope:** MOSFET, P-channel JFET, AC small-signal analysis, SPICE/ngspice, web UI/Flask, database, GUI framework

## Functional Requirements

| ID | Requirement | Input | Output |
|---|---|---|---|
| FR-01 | รับค่า `IDSS`, `VP` และสร้างข้อมูล Transfer curve ในช่วง `VP <= VGS <= 0` | `IDSS` (mA), `VP` (V), จำนวนจุด/ช่วง VGS | รายการจุด (`VGS` V, `ID` mA) และกราฟ `ID vs VGS` |
| FR-02 | คำนวณจุดทำงาน self-bias จากพารามิเตอร์วงจร | `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS` (mA), `VP` (V) | `IDQ` (mA), `VGSQ` (V), `VDSQ` (V), สถานะการทำงาน |
| FR-03 | ตรวจความถูกต้องของอินพุตและช่วงแบบจำลองก่อนแสดงผล | ค่าพารามิเตอร์ทั้งหมด | ข้อความ error/warning ที่ชัดเจน และไม่แสดง success ปลอม |
| FR-04 | แสดงกราฟ Transfer Characteristic พร้อมแกนและหน่วย | ข้อมูล transfer curve | ไฟล์ `outputs/transfer_curve.png` (และแสดงบนหน้าจอเมื่อรัน) |

## Non-functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | ทุกค่าที่แสดงต้องมีหน่วยชัดเจน (`mA`, `V`, `kΩ`) และใช้ระบบหน่วยเดียวกันทั้งโปรแกรม |
| NFR-02 | โปรแกรมต้องรันซ้ำได้ด้วยคำสั่งที่ระบุใน README และให้ผลเปลี่ยนตาม input ที่เปลี่ยน |
| NFR-03 | โค้ดแยกความรับผิดชอบเป็นโมดูลคำนวณกับส่วน CLI เพื่อให้ตรวจสมการได้ง่าย |

## Input / Output Contract

### Input

| Name | Meaning | Unit | Valid range / rule |
|---|---|---:|---|
| `IDSS` | Drain current at `VGS = 0` | mA | `> 0` |
| `VP` | Gate-source cutoff voltage (`VGS(off)`) | V | `< 0` for N-channel |
| `VGS` sweep | ช่วงแรงดันสำหรับกราฟ transfer | V | ใช้ช่วง `VP <= VGS <= 0` |
| `VDD` | Drain supply voltage | V | `> 0` |
| `RD` | Drain resistor | kΩ | `> 0` |
| `RS` | Source resistor (self-bias) | kΩ | `> 0` |

หน่วยที่ใช้ทั้งระบบ: `mA`, `kΩ`, `V` (คูณกันได้ตรงเป็น `V` เพราะ `mA * kΩ = V`)

### Output

| Name | Unit | Meaning |
|---|---:|---|
| Transfer points | V, mA | จุด (`VGS`, `ID`) ตาม Shockley model |
| `IDQ` | mA | Drain current at Q-point |
| `VGSQ` | V | Gate-source voltage at Q-point |
| `VDSQ` | V | Drain-source voltage at Q-point |
| `status` | text | `VALID_SATURATION`, `CUTOFF`, `INVALID_INPUT`, `MODEL_NOT_APPLICABLE` |

### Cases that cannot be trusted as a valid Q-point

- Input นอกช่วง/หน่วยไม่สมเหตุผล → `INVALID_INPUT` (error)
- `VGS <= VP` → `CUTOFF` (`ID ~ 0`)
- `VGS > 0` สำหรับ lab นี้ → `MODEL_NOT_APPLICABLE`/reject (นอกขอบเขต)
- ได้ root แต่ `VDS < VGS - VP` → `MODEL_NOT_APPLICABLE` พร้อม warning (ไม่ใช่ success)

## Acceptance Criteria

| Case | Input | Expected behavior |
|---|---|---|
| AC-01 (J1) | `IDSS=8 mA, VP=-4 V, VGS=0 V` | ได้ `ID = 8.000 mA` |
| AC-02 (J2) | `IDSS=8 mA, VP=-4 V, VGS=-4 V` | ได้ `ID = 0.000 mA` (cutoff boundary) |
| AC-03 (J3) | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | ได้ `ID = 2.000 mA` ตาม Shockley |
| AC-04 (J4) | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | ได้ Q-point ในช่วง `VP <= VGS <= 0` และผ่าน `VDS >= VGS-VP` พร้อมค่า `IDQ,VGSQ,VDSQ` |
| AC-05 (J5) | เปลี่ยนจาก J4 เป็น `VDD=6 V` | โปรแกรมต้องไม่รายงาน success เท็จ; ต้องเตือน `MODEL_NOT_APPLICABLE` เพราะ `VDS` ไม่ผ่านเงื่อนไข saturation |
| AC-06 (J6) | `VP >= 0` หรือ `VGS > 0` | แจ้ง input/model-limit error ที่ชัดเจน |

## Architecture / Data Flow

```text
User Inputs (CLI)
  IDSS,VP,VGS-range / VDD,RD,RS,IDSS,VP
        |
        v
+---------------------------+
| Validate Units / Ranges   |---- invalid ----> Error message (no fake result)
+---------------------------+
        | valid
        +------------------------------+
        |                              |
        v                              v
+-------------------+          +----------------------+
| Transfer Model    |          | Self-Bias Solver     |
| ID = IDSS*(1-VGS/VP)^2       | bisection on VGS in  |
| loop/array points |          | [VP,0], find root    |
+-------------------+          | VGS = -ID*RS         |
        |                      +----------------------+
        |                              |
        v                              v
+-------------------+          +----------------------+
| Plot + Table      |          | Region Check         |
| ID(mA) vs VGS(V)  |          | VDS >= VGS-VP ?      |
| outputs/transfer_ |          | VALID / WARNING      |
| curve.png         |          +----------------------+
        \______________________________/
                        |
                        v
              Results shown to student
              (student verifies by hand)
```

**Module responsibilities**
- `src/jfet_model.py`: ตรวจพารามิเตอร์ JFET, คำนวณ `ID` จาก Shockley, สร้างจุด transfer curve
- `src/self_bias.py`: แก้ self-bias ด้วย bisection (physical range), คำนวณ `VGSQ/IDQ/VDSQ`, ตรวจ saturation
- `src/main.py`: CLI/demo runner, แสดงตาราง, สร้างกราฟ, รันเคสตัวอย่าง
- `docs/validation.md`: บันทึกผลคำนวณมือเทียบผลโปรแกรม

## Design Decisions

- ใช้ **bisection** บนช่วง `VP <= VGS <= 0` แทนการหยิบ root สูตรกำลังสองตรง ๆ เพื่อให้ physical range ถูกบังคับโดยโครงสร้างของ solver
- ใช้หน่วย `mA, kΩ, V` ตลอดเพื่อให้ตรงกับโจทย์และคำนวณง่าย (`mA*kΩ=V`)
- แยก `INVALID_INPUT` ออกจาก `MODEL_NOT_APPLICABLE` เพื่อไม่ให้คนใช้สับสนระหว่างกรอกค่าผิดกับวงจรออกนอกช่วงโมเดล
- ไม่ทำ web/GUI เพื่อคง scope ให้จบและตรวจสมการได้ตรง
