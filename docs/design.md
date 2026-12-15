# Lab 05 · JFET Analyzer — Design

> เอกสารนี้ทำหน้าที่เป็น **design doc** ของโปรเจกต์ใหม่ `jfet-analyzer` ตาม Step 3–4 ของใบงาน Lab 05  
> แนวคิด `Before AI` ของนักศึกษาอยู่ใน `docs/ideas.md` (ข้อความต้นฉบับถูกเก็บโดยไม่แต่งแทน)

---

## 1. Intent and why

นักศึกษาต้องการเครื่องมือที่ช่วยให้เห็นความสัมพันธ์ระหว่างแรงดันไบอัสที่ขา Gate–Source กับกระแส Drain ของ N-channel JFET และหาจุดทำงานแบบ Self-Bias ที่เสถียร แม้ค่าของอุปกรณ์จริงจะกระจายตัวมาก โจทย์ตั้งต้นของนักศึกษามาจากปัญหาการขยายสัญญาณอ่อนจากแหล่งอิมพีแดนซ์สูง แต่ใบงาน Lab 05 จำกัด Scope ให้เป็น **DC Transfer Characteristic + DC Self-Bias ตามแบบจำลอง Shockley** เท่านั้น ดังนั้นงานชิ้นนี้จึงเป็น “ฐาน engineering ที่ตรวจสอบได้” สำหรับโจทย์นั้น ไม่ใช่เครื่องขยายสัญญาณ AC

เป้าหมายหลักของ CLO3 คือให้ Problem Statement, Requirements, Input/Output Contract และ Architecture เชื่อมกับโค้ดจริงได้ และนักศึกษาตรวจผลด้วยตนเองจากสมการ ไม่ใช่เชื่อคำ AI

---

## 2. Goals / Non-goals / Anti-goals

### Goals

1. คำนวณ `ID = IDSS(1 − VGS/VP)²` เฉพาะช่วง `VP ≤ VGS ≤ 0` โดยกำหนด `VP < 0` สำหรับ N-channel JFET
2. จัดการกรณี `VGS ≤ VP` เป็น cutoff และ `VGS > 0` หรือ `VP ≥ 0` เป็น input/model error
3. สร้าง Self-Bias Q-point จาก `VGS = −ID·RS` โดยเลือก **physical root** เท่านั้น แล้วตรวจ `VDS ≥ VGS − VP`
4. แสดงกราฟ `ID (mA) vs VGS (V)` ที่มีแกนและหน่วยครบ
5. บันทึกผลจริงอย่างน้อย 4 cases พร้อม Expected / Observed / PASS–FAIL และการคำนวณอ้างอิง
6. เก็บโปรเจกต์ใน GitHub Repository ใหม่ `jfet-analyzer` ที่รันซ้ำได้จาก README

### Non-goals

- AC small-signal analysis, voltage gain, Miller effect, frequency response
- SPICE / ngspice, Flask / web UI, Playwright, Jupyter required, MOSFET, พารามิเตอร์ของอุปกรณ์จริงนอกแบบจำลองอุดมคติ
- แรงดันพังทลาย `V(BR)GSS`, `VDS(max)` และการสลับขา D–S — ถูกกล่าวถึงเป็นข้อควรระวังใน `ideas.md` แต่ **ไม่ได้จำลองในโค้ด**
- การออกแบบ exhaustive library ของ JFET ทุกเบอร์

### Anti-goals

- แสดง root ที่อยู่นอก `VP ≤ VGS ≤ 0` เป็น Q-point ที่เชื่อถือได้
- ผสมหน่วยเช่น mA กับ Ω หรือ A กับ kΩ โดยไม่แปลง
- แต่งตัวเลข กราฟ หรือผลทดสอบขึ้นมาเอง

---

## 3. Constraints and decisions already made

| เรื่อง | การตัดสินใจ | เหตุผล |
|---|---|---|
| Repository | `B6807757/jfet-analyzer` (ใหม่ เปล่า branch `main`) | ใบงานห้ามส่งใน Repository BJT เดิม |
| อุปกรณ์ | N-channel JFET 1 ชนิด กำหนด `VP = VGS(off) < 0` | ตรงตามบรรทัด 69 ของใบงาน ลดความสับสนเรื่องเครื่องหมาย |
| แนวทางที่เลือก | **Approach A — DC-only** (ดูข้อ 4) | ตรง Scope และ Rubric มากที่สุด |
| รูปแบบโปรแกรม | Python CLI + สคริปต์ matplotlib ที่สร้าง PNG | รันซ้ำง่าย ไม่ต้องเปิด Notebook ไม่เพิ่ม dependency |
| ระบบหน่วย | **mA · kΩ · V** ทั่วทั้งระบบ | `mA × kΩ = V` ตรงตัวอย่างในใบงาน (`IDSS=8 mA`, `RD=2 kΩ`, `RS=1 kΩ`, `VDD=15 V`) ไม่ต้องแปลงข้ามระบบ |
| Dependency | Python Standard Library + `matplotlib` | ใบงานอนุญาต และไม่จำเป็นต้องใช้ Pandas/SciPy/Flask |
| แนวทางหา root | Bisection บนช่วง `ID ∈ [0, |VP|/RS]` | อธิบายได้และบังคับ physical root โดยไม่เลือก root จากสมการกำลังสองแบบลอย ๆ |

---

## 4. Approaches considered

### Approach A — DC-only CLI (เลือก)

ทำเฉพาะ Transfer Model และ Self-Bias Solver ตาม Shockley แสดงผลเป็นตารางข้อความ + กราฟ PNG เดียว เรื่อง “ขยายสัญญาณอ่อน / แรงดันตกบนโหลด / Miller effect” ที่นักศึกษาเขียนไว้ใน `Before AI` ถูกเก็บเป็น **Motivation + Out-of-Scope** ไม่ได้ถูกแปลงเป็นฟีเจอร์

**Trade-off:** ตรงใบงานและ Rubric 10/10 ที่สุด แต่ไม่ตอบคำถาม small-signal gain โดยตรง

### Approach B — เพิ่ม small-signal gain

เพิ่ม `gm = 2·sqrt(IDSS·ID)/|VP|` และ `Av ≈ −gm·RD` เป็นผลลัพธ์ที่สาม

**Trade-off:** ใกล้ไอเดียเดิมของนักศึกษา แต่ออกจาก Scope ที่บรรทัด 51 กำหนด ต้องเพิ่ม Acceptance Criteria และอาจถูกตัดคะแนน **ปฏิเสธ**

### Approach C — Jupyter Notebook แทน CLI

**Trade-off:** อ่านลำดับการคำนวณได้สวย แต่รันซ้ำใน GitHub CLI ยากกว่าและเพิ่ม dependency **ปฏิเสธ**

> นักศึกษาเลือก **A** แล้วในระหว่างการทบทวนแนวคิด

---

## 5. Problem statement (2–3 ประโยค)

นักศึกษาวิศวกรรมและผู้ที่สนใจวงจรต้องการเครื่องมือที่บอกว่าการเปลี่ยน `VGS` ของ N-channel JFET ส่งผลต่อ `ID` อย่างไร และจะเลือกแรงดัน Self-Bias ให้จุดทำงานอยู่ในย่านอิ่มตัวได้อย่างไร แม้ค่า `IDSS` และ `Vp` ของอุปกรณ์แต่ละตัวจะกระจายตัว โปรแกรมนี้จะรับพารามิเตอร์ของ JFET แล้วคืนกราฟ Transfer และ Q-point พร้อมการตรวจว่าผลที่ได้อยู่ในขอบเขตของแบบจำลอง Shockley หรือไม่ เพื่อให้ผู้ใช้ตรวจคำตอบได้ด้วยสมการของตัวเอง

---

## 6. Functional Requirements

| ID | Requirement | Input | Output |
|---|---|---|---|
| **FR-01** | ประเมินกระแส Drain ตาม Shockley เฉพาะ `VP < VGS ≤ 0`; ที่ `VGS = VP` ให้ cutoff | `IDSS` (mA, >0), `VP` (V, <0), `VGS` (V) | structured result: `status` (`valid`/`cutoff`/`out_of_range`/`invalid`), `id_ma`, `message` |
| **FR-02** | สร้างชุดข้อมูลและกราฟ Transfer Characteristic | `IDSS`, `VP`, จำนวนจุด (default 201), ช่วงเริ่มต้น `[VP, 0]` | list/dict ของ `(VGS_V, ID_mA)` + `outputs/transfer_curve.png` แกนมีหน่วย |
| **FR-03** | แก้ Self-Bias หา Q-point แบบ physical root | `VDD` (V, >0), `RD` (kΩ, ≥0), `RS` (kΩ, >0), `IDSS`, `VP` | `IDQ_mA`, `VGSQ_V`, `VD_V`, `VS_V`, `VDSQ_V`, `status` (`OK`/`WARNING`/`INVALID`), `message` |
| **FR-04** | รันผ่าน CLI และรายงานผลอย่างชัดเจน | `python -m src.cli` พร้อม subcommand `transfer` / `curve` / `bias` | ตารางข้อความ, ไฟล์กราฟ; exit `0` เมื่อคำนวณสำเร็จแม้เป็น cutoff/warning, exit `2` เมื่อ input invalid หรืออยู่นอกแบบจำลอง (ดู §8.4) |
| **FR-05** | ตรวจเงื่อนไขย่านอิ่มตัวและแจ้งเตือนแทนการอ้างผลสำเร็จ | ผลจาก FR-03 | ถ้า `VDS < VGS − VP` ให้ `WARNING: saturation model not applicable` และไม่เรียกค่านี้ว่า Q-point ที่เชื่อถือได้ |

---

## 7. Non-functional Requirements

| ID | Requirement |
|---|---|
| **NFR-01** | หน่วยชัดเจนและสอดคล้องทั้งระบบ: ใช้ mA, kΩ, V; ทุกตารางและแกนกราฟระบุหน่วย; ห้ามผสมหน่วยโดยไม่แปลง |
| **NFR-02** | ไม่แสดงผลสำเร็จเท็จ: input ผิดหรืออยู่นอกแบบจำลองต้องได้ error/warning ที่อธิบายเหตุผล |
| **NFR-03** | รันซ้ำได้: ไม่เรียก network, ไม่สุ่มค่า, ผลขึ้นกับ input ปัจจุบันเท่านั้น; ถ้าไม่มี `matplotlib` ให้คำนวณและพิมพ์ชุดข้อมูลได้ตามปกติ แจ้งว่าไม่ได้สร้าง PNG และพิมพ์คำแนะนำติดตั้ง โดยยัง exit `0` ถ้าการคำนวณถูกต้อง |
| **NFR-04** | โค้ดเล็กและแยกหน้าที่ชัดตาม Architecture; ใช้เฉพาะ Standard Library + matplotlib |

---

## 8. Input / Output Contract

### 8.1 ระบบหน่วย

ทุกค่าที่ป้อนทาง CLI และทุกค่าที่พิมพ์ออกมาใช้ **mA, kΩ, V** ความสัมพันธ์ที่ใช้คือ `V = mA × kΩ` และ `V = V` ไม่มีการนำ A ไปคูณ kΩ หรือ mA ไปคูณ Ω

### 8.2 Inputs

| ตัวแปร | ความหมาย | หน่วย | ช่วงที่ยอมรับ | กรณีปฏิเสธ |
|---|---|---|---|---|
| `IDSS` | Drain current ที่ `VGS = 0` | mA | `> 0` | ≤0, ไม่ใช่ตัวเลข, infinity/NaN |
| `VP` | Pinch-off / `VGS(off)` ของ N-channel | V | `< 0` | `≥ 0` → INVALID (ใบงาน J6) |
| `VGS` | แรงดัน Gate–Source ที่ต้องการประเมิน | V | `VP < VGS ≤ 0` → ใช้ Shockley; `VGS = VP` และ `VGS < VP` → cutoff (`ID≈0`) | `VGS > 0` → out_of_range/exit 2 พร้อมข้อความว่าอยู่นอก Scope (ห้ามต่อสมการกำลังสอง) |
| `VDD` | แรงดันจ่าย | V | `> 0` | ≤0 |
| `RD` | Drain resistor | kΩ | `≥ 0` | `< 0` |
| `RS` | Source resistor | kΩ | `> 0` | `≤ 0` (ต้องใช้สร้าง `VGS = −ID·RS`) |
| `points` | จุดตัวอย่างกราฟ | จุด | `≥ 2` (default 201) | `< 2` |

> ขอบเขตเชิงพาณิชย์ เช่น `VDS(max)` หรือ `V(BR)GSS` **ไม่ได้ถูกจำลอง** และถูกระบุใน Out-of-Scope

### 8.3 Outputs

| Output | รูปแบบ | หมายเหตุ |
|---|---|---|
| Transfer point | dict/tuple: `VGS_V`, `ID_mA`, `status`, `message` | `ID_mA` เป็นศูนย์เมื่อ cutoff |
| Transfer dataset | list ของคู่ `(VGS_V, ID_mA)` พร้อม count | ใช้วาดกราฟและตรวจ J1–J3 |
| Transfer plot | `outputs/transfer_curve.png` | แกน X = `VGS (V)`, แกน Y = `ID (mA)`, มี title/grid; มีจุด Q เฉพาะเมื่อส่ง bias arguments ให้ `curve` (ดู §8.5) |
| Self-bias result | dict: `IDQ_mA`, `VGSQ_V`, `VD_V`, `VS_V`, `VDSQ_V`, `status`, `message`, `root_method` | `status=OK` ก็ต่อเมื่อผ่านทุกเงื่อนไข; `WARNING` เมื่อ saturation ไม่ผ่าน |
| CLI report | ข้อความ + exit code | invalid input → exit code ≠ 0 และข้อความอธิบาย |

### 8.4 CLI exit code contract

| กรณี | ผลที่พิมพ์ | exit code |
|---|---|---|
| `transfer` ที่ `VP < VGS ≤ 0` หรือ `VGS ≤ VP` | ตาราง `ID` พร้อม `status=valid` หรือ `cutoff` | `0` |
| `curve` สำเร็จ (มีหรือไม่มี matplotlib ก็ตาม) | พิมพ์ชุดข้อมูล; ถ้าไม่มี matplotlib แจ้งว่าไม่สร้าง PNG | `0` |
| `bias` ที่ root อยู่ในช่วงและ saturation ผ่าน | Q-point `status=OK` | `0` |
| `bias` ที่ root อยู่ในช่วงแต่ `VDS < VGS−VP` | แสดงตัวเลขพร้อม `WARNING: saturation model not applicable` และข้อความว่าไม่ใช่ Q-point ที่เชื่อถือได้ | `0` (คำนวณสำเร็จ แต่ผลไม่ผ่านเงื่อนไขแบบจำลอง) |
| `VP ≥ 0`, `VGS > 0`, `IDSS ≤ 0`, `VDD ≤ 0`, `RS ≤ 0`, `RD < 0`, `points < 2` | ข้อความ error ที่บอกเหตุผล **ไม่พิมพ์ `ID`/Q-point ราวกับผลถูกต้อง** | `2` |

> เหตุผลที่ J5 ยัง exit `0`: ความล้มเหลวเป็น **ข้อจำกัดของแบบจำลอง** ไม่ใช่ input ผิด; การบังคับ exit `2` จะทำให้ดูเหมือนโปรแกรมรันไม่สำเร็จทั้งที่คำนวณครบ ตามที่ต้องการคือต้องเห็น WARNING อย่างชัดเจน

### 8.5 กราฟและจุด Q

- `curve` เป็นคำสั่งที่สร้าง `outputs/transfer_curve.png` เสมอเมื่อมี matplotlib
- `curve` รับ bias arguments เสริม (`--vdd --rd --rs`) ถ้ส่งครบจะเรียก Self-Bias Solver แล้วทำเครื่องหมาย Q ลงบน**กราฟเดียวกัน** พร้อมข้อความว่า `Q: ID=..., VGS=...`
- `bias` ไม่เขียนกราฟ; หน้าที่คือพิมพ์ Q-point และ status เท่านั้น
- ถ้าต้องการหลักฐานกราฟพร้อม Q ให้รัน `curve` พร้อม bias args; ไม่มีไฟล์ที่สอง

---

## 9. Physics / Model rules encoded

1. `ID = IDSS·(1 − VGS/VP)²` เฉพาะ `VP < VGS ≤ 0` และ `VP < 0` (ที่ `VGS = VP` ค่าสมการก็เป็น 0 อยู่แล้ว แต่ใบงาน AC-02 กำหนดให้รายงานเป็น cutoff)
2. `VGS ≤ VP` → `ID ≈ 0`, `status=cutoff`
3. `VGS > 0` → ปฏิเสธ: gate PN อาจ forward conduct และอยู่นอก Lab scope
4. Self-bias: `VG ≈ 0`, `VS = ID·RS`, `VGS = −ID·RS`, `VD = VDD − ID·RD`, `VDS = VDD − ID·(RD+RS)`
5. Bisection หา `ID` ใน `[0, |VP|/RS]` ด้วย `f(ID) = ID − IDSS·(1 − ID·RS/|VP|)²`; เลือก root ที่ทำให้ `VP ≤ VGS ≤ 0`
6. ตรวจ saturation: `VDS ≥ VGS − VP`; ถ้าไม่ผ่านให้ WARNING แทนการอ้าง Q-point ที่เชื่อถือได้

---

## 10. Acceptance Criteria

| ID | Case | Input / condition | Expected behaviour |
|---|---|---|---|
| **AC-01** | J1 | `IDSS=8`, `VP=−4`, `VGS=0` | `ID=8 mA`, `status=valid` |
| **AC-02** | J2 | `IDSS=8`, `VP=−4`, `VGS=−4` | `ID≈0`, `status=cutoff` |
| **AC-03** | J3 | `IDSS=8`, `VP=−4`, `VGS=−2` | `ID=2 mA` จาก `8(1−0.5)²`, `status=valid` |
| **AC-04** | J4 | `VDD=15`, `RD=2`, `RS=1`, `IDSS=8`, `VP=−4` | `IDQ=2 mA`, `VGSQ=−2 V`, `VDSQ=9 V`, root อยู่ในช่วง, saturation ผ่าน |
| **AC-05** | J5 | เหมือน J4 แต่ `VDD=6` | `IDQ` ยังอยู่ในช่วงแต่ `VDSQ=0 V < 2 V` → `WARNING: saturation model not applicable` |
| **AC-06** | J6 | `VP=0` หรือ `VGS>0` | error/warning เรื่อง model limit หรือ input validation ไม่มี `ID` ที่ถูกอ้างว่า valid |

> ตัวเลขใน AC-04/AC-05 เป็น **expected reference จากการแทนค่าในสมการ**; ผลที่ observations จริงจะถูกจดใน `docs/validation.md` หลังรันโปรแกรม

---

## 11. Out-of-Scope

- AC small-signal gain, Miller effect, frequency response, การขยายสัญญาณจริง
- แรงดันเอาต์พุตข้าม active load / current source ที่ใช้ขับโหลด
- SPICE/ngspice, web UI, Flask, Playwright, GUI, MOSFET
- พฤติกรรม breakdown, gate forward conduction, parasitic capacitance, การสลับขา D–S
- การปรับเทียบกับอุปกรณ์จริงหรือ dozens of device models

เหตุผล: ใบงานบรรทัด 51 จำกัด Scope ให้ DC Shockley + Self-Bias เพื่อให้عملภายใน 180 นาที และ Rubric ให้คะแนนกับ requirements/diagram/validation มากกว่าการเพิ่มฟีเจอร์

---

## 12. Architecture / Data flow

```mermaid
flowchart LR
    A["User Inputs<br/>CLI: transfer / curve / bias<br/>IDSS, VP, VGS, VDD, RD, RS"] --> B["Validate<br/> units mA·kΩ·V<br/> ranges + model limits"]
    B -->|transfer| C["Transfer Model<br/>src/jfet_model.py<br/>drain_current() · transfer_curve()"]
    B -->|self-bias| D["Self-Bias Solver<br/>src/self_bias.py<br/>solve_self_bias() · check_saturation()"]
    B -->|invalid| E["Results<br/>error / warning<br/>no fake success"]
    C --> E
    D --> E
    E --> F["Student Verify<br/>docs/validation.md<br/>J1–J6 + manual substitution"]
```

### Module responsibilities

| โมดูล | หน้าที่ | รับ | ส่ง |
|---|---|---|---|
| `src/jfet_model.py` | ตรวจ input ของ transfer, คำนวณ `ID`, สร้างชุดข้อมูลกราฟ | `IDSS`, `VP`, `VGS`, `points` | dict/status และ dataset |
| `src/self_bias.py` | ตรวจ input bias, bisection หา root, คำนวณ node voltages, ตรวจ saturation | `VDD`, `RD`, `RS`, `IDSS`, `VP` | Q-point dict พร้อม status |
| `src/plotting.py` | วาดกราฟด้วย matplotlib | dataset, ไม่บังคับ Q-point | `outputs/transfer_curve.png` |
| `src/cli.py` | argparse, เรียกโมดูลข้างบน, พิมพ์ตาราง, กำหนด exit code ตาม §8.4 | args_from_user | report + exit status |
| `src/__init__.py` | ทำให้ `python -m src.cli` เป็นคำสั่งมาตรฐาน | — | package |
| `docs/validation.md` | หลักฐานที่นักศึกษาตรวจเอง | ผลรันจริง + สมการอ้างอิง | ตาราง PASS/FAIL |

**คำสั่งรันที่ใช้ใน README และ validation ทุกที่:** `python -m src.cli <subcommand> ...` จาก root ของ repository

การไหลคือ **Input → Validate → (Transfer หรือ Self-Bias) → Result + Plot → Student Verify** ครบตามภาพตัวอย่างในใบงาน

---

## 13. Programming concepts ที่จะใช้

- **Function + parameters + return:** `drain_current(IDSS, VP, VGS)` คืน dict; `solve_self_bias(...)` คืน dict
- **Condition / `if`:** แยก valid / cutoff / out_of_range / invalid / warning
- **Loop / list:** สร้างจุดตัวอย่าง `points` ตำแหน่งจาก `VP` ถึง `0`
- **Dictionary / structured output:** ทุกผลมี `status`, `message`, หน่วยกำกับ
- **Debugging:** ถ้าค่าไม่ตรงให้ตรวจลำดับ units → equations → conditions → root ที่เลือก

---

## 14. What is left to the builder

### ตัดสินใจเพิ่มหลัง reviewer อ่าน (เป็น calls ของผู้เขียน ไม่ได้รออนุมัติแยก)

1. ที่ `VGS = VP` ให้ status เป็น `cutoff` ตาม AC-02 แม้สมการจะให้ค่า 0 — ข้อนี้ใบงานตัดให้แล้ว
2. J5 (saturation ไม่ผ่าน) พิมพ์ WARNING แต่ exit `0`; input ผิด/นอกแบบจำลอง exit `2` — ดู §8.4
3. `curve` เป็นคนสร้าง PNG และรับ bias args เสริมเพื่อทำเครื่องหมาย Q; `bias` ไม่เขียนกราฟ — ดู §8.5
4. ไม่มี matplotlib → ยังคำนวณ/พิมพ์ชุดข้อมูลและ exit `0` แจ้งว่าไม่สร้าง PNG — ดู NFR-03
5. ใช้ `python -m src.cli ...` เป็นคำสั่งเดียวใน README/validation พร้อม `src/__init__.py`

### ยังเป็น calls ของผู้เขียนโค้ด

- ชื่อ function ที่แน่นอนและ signature ของ `plot_transfer_curve`
- รูปแบบตารางข้อความใน CLI และสไตล์กราฟ (สี/grid)
- โครงสร้าง `unittest` เล็ก ๆ ที่ map กับ AC-01…AC-06 (ใบงานไม่บังคับแต่ช่วยการตรวจ)
- ข้อความ commit และลำดับ push ไปยัง origin

---

## 15. Approval status

**Design reviewed and approved by me**  
_Status: อนุมัติแล้วโดยเจ้าของโปรเจกต์ วันที่ 2026-12-15_  
_เหตุผลสั้น ๆ:_ ขอบเขต DC ตรงใบงานและ Rubric มากที่สุด และ Input/Output Contract เชื่อมกับโมดูลจริงได้ตรวจสอบได้
