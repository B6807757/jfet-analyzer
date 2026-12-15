# Lab 05 · Validation Evidence

ทุกผลด้านล่างมาจากการรันโปรแกรมจริงใน repository นี้ ไม่ใช่ค่าที่เขียนล่วงหน้า  
Units: `ID` เป็น mA, `VGS`/`VDS`/`VDD` เป็น V, `RD`/`RS` เป็น kΩ

## 1. Automated test suite

คำสั่ง:

```bash
python -m unittest discover -s tests -v
```

ผลจริง: **Ran 30 tests — OK**

## 2. Case table J1–J6

| Case | Input | Expected | Observed (actual output) | PASS/FAIL |
|---|---|---|---|---|
| **J1** | `IDSS=8 mA`, `VP=−4 V`, `VGS=0 V` | `ID = IDSS = 8 mA`, valid | `VGS = 0.000 V \| ID = 8.000 mA \| status = valid`; exit `0` | **PASS** |
| **J2** | `IDSS=8 mA`, `VP=−4 V`, `VGS=−4 V` | cutoff, `ID ≈ 0` | `VGS = -4.000 V \| ID = 0.000 mA \| status = cutoff`; exit `0` | **PASS** |
| **J3** | `IDSS=8 mA`, `VP=−4 V`, `VGS=−2 V` | `ID = 8(1−0.5)² = 2 mA` | `VGS = -2.000 V \| ID = 2.000 mA \| status = valid`; exit `0` | **PASS** |
| **J4** | `VDD=15 V`, `RD=2 kΩ`, `RS=1 kΩ`, `IDSS=8 mA`, `VP=−4 V` | physical Q-point, saturation ผ่าน | `IDQ=2.000 mA`, `VGSQ=-2.000 V`, `VDSQ=9.000 V`, `status=OK`; exit `0` | **PASS** |
| **J5** | เหมือน J4 แต่ `VDD=6 V` | ต้องมี Warning เพราะ `VDS < VGS−VP` | `IDQ=2.000 mA`, `VGSQ=-2.000 V`, `VDSQ=0.000 V`, `status=WARNING`, `WARNING: saturation model not applicable (VDS < VGS - VP)`; exit `0` | **PASS** |
| **J6a** | `VP=0 V`, `VGS=−2 V` | ปฏิเสธ input (VP ต้องติดลบ) | `ERROR: VP must be less than 0 V for an N-channel JFET`; exit `2` | **PASS** |
| **J6b** | `IDSS=8 mA`, `VP=−4 V`, `VGS=1 V` | ปฏิเสธเพราะอยู่นอก Scope | `VGS > 0 V is outside Lab 05 scope; gate forward bias is not modeled`; exit `2` | **PASS** |

## 3. Commands and observed output

### J1

```bash
python -m src.cli transfer --idss 8 --vp -4 --vgs 0
```

```text
VGS = 0.000 V | ID = 8.000 mA | status = valid
EXIT=0
```

### J2

```bash
python -m src.cli transfer --idss 8 --vp -4 --vgs -4
```

```text
VGS = -4.000 V | ID = 0.000 mA | status = cutoff
EXIT=0
```

### J3

```bash
python -m src.cli transfer --idss 8 --vp -4 --vgs -2
```

```text
VGS = -2.000 V | ID = 2.000 mA | status = valid
EXIT=0
```

### J4

```bash
python -m src.cli bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

```text
IDQ = 2.000 mA
VGSQ = -2.000 V
VD = 11.000 V
VS = 2.000 V
VDSQ = 9.000 V
status = OK
Q-point is in saturation
EXIT=0
```

### J5

```bash
python -m src.cli bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

```text
IDQ = 2.000 mA
VGSQ = -2.000 V
VD = 2.000 V
VS = 2.000 V
VDSQ = 0.000 V
status = WARNING
WARNING: saturation model not applicable (VDS < VGS - VP)
EXIT=0
```

### J6a

```bash
python -m src.cli transfer --idss 8 --vp 0 --vgs -2
```

```text
ERROR: VP must be less than 0 V for an N-channel JFET
EXIT=2
```

### J6b

```bash
python -m src.cli transfer --idss 8 --vp -4 --vgs 1
```

```text
VGS > 0 V is outside Lab 05 scope; gate forward bias is not modeled
EXIT=2
```

## 4. Transfer curve evidence

คำสั่ง:

```bash
python -m src.cli curve --idss 8 --vp -4 --points 201 --vdd 15 --rd 2 --rs 1 --output outputs/transfer_curve.png
```

ผลจริงโดยสรุป:

- ตารางมี **201 จุด** ตั้งแต่ `VGS = −4.000 V` ถึง `VGS = 0.000 V`
- จุดแรก: `VGS = -4.000 V | ID = 0.0000 mA | status = cutoff`
- จุดสุดท้าย: `VGS = 0.000 V | ID = 8.0000 mA | status = valid`
- รายงาน Q-point เพิ่มเติม: `Q: ID=2.000 mA, VGS=-2.000 V`, `Q status = OK`
- สร้างไฟล์ `outputs/transfer_curve.png` ขนาด **43,996 bytes**
- กราฟมีแกน `VGS (V)`, `ID (mA)`, เครื่องหมาย Q-point และข้อความ `Q: ID=2.000 mA, VGS=-2.000 V` จาก `VDD=15 V`, `RD=2 kΩ`, `RS=1 kΩ`

## 5. Manual reference calculations

### 5.1 Transfer model (J3)

แทนค่า `IDSS = 8 mA`, `VP = −4 V`, `VGS = −2 V` ในสมการ Shockley:

```text
ID = IDSS (1 − VGS/VP)²
   = 8 (1 − (−2)/(−4))²
   = 8 (1 − 0.5)²
   = 8 (0.5)²
   = 2.000 mA
```

โปรแกรมรายงาน `2.000 mA` ตรงกับมือ → **PASS**

### 5.2 Self-bias model (J4)

จาก `VGS = −ID·RS` และ `RS = 1 kΩ`:

```text
ID = IDSS (1 − VGS/VP)²
ID = 8 (1 − (−ID·1)/(−4))²
ID = 8 (1 − ID/4)²
```

กระจายสมการได้:

```text
ID = 8 − 4·ID + 0.5·ID²
0.5·ID² − 5·ID + 8 = 0
ID² − 10·ID + 16 = 0
(ID − 2)(ID − 8) = 0
```

ดังนั้นรากคือ `ID = 2 mA` และ `ID = 8 mA`:

- `ID = 8 mA` → `VGS = −8 V` ซึ่งน้อยกว่า `VP = −4 V` → อยู่นอกช่วง `VP ≤ VGS ≤ 0` → **ปฏิเสธ**
- `ID = 2 mA` → `VGS = −2 V` อยู่ในช่วง → **เลือกเป็น physical root**

ตรวจโหนดและ Saturation:

```text
VS  = ID·RS = 2·1 = 2 V
VD  = VDD − ID·RD = 15 − 2·2 = 11 V
VDS = VDD − ID(RD+RS) = 15 − 2(2+1) = 9 V
VGS − VP = −2 − (−4) = 2 V
VDS = 9 V ≥ 2 V → saturation ผ่าน
```

โปรแกรมรายงาน `IDQ=2.000 mA`, `VGSQ=-2.000 V`, `VDSQ=9.000 V`, `status=OK` ตรงกับมือ → **PASS**

### 5.3 Why J5 is a WARNING

กรณี `VDD = 6 V` สมการ Self-Bias ให้ `IDQ = 2 mA` และ `VGSQ = −2 V` เหมือนเดิม แต่:

```text
VDS = 6 − 2(2+1) = 0 V
VGS − VP = 2 V
VDS = 0 V < 2 V → saturation ไม่ผ่าน
```

โปรแกรมจึงไม่เรียกผลนี้ว่า Q-point ที่เชื่อถือได้ แต่แสดง `WARNING: saturation model not applicable` → **PASS** ตาม Acceptance Criteria

## 6. Evidence files

- `outputs/transfer_curve.png` — กราฟจริงที่สร้างจากคำสั่งในข้อ 4
- `docs/design.md` — Requirements, Input/Output Contract, Architecture, Acceptance Criteria
- `docs/ideas.md` — Before AI และ AI Review
## 7. Interactive mode (IA-01 … IA-05)

โหมด interactive ถามค่าทีละตัวแล้วเรียก show_transfer_curve เพื่อเปิดหน้าต่างกราฟ (ไม่เขียนทับ PNG หลักฐาน) ทดสอบด้วย unittest.mock ต่อ uiltins.input และ show_transfer_curve.

| Case | Input | Expected | Observed (actual test/output) | PASS/FAIL |
|---|---|---|---|---|
| IA-01 | IDSS=8, VP=-4, points=5, Q=
 | พิมพ์ตาราง Transfer + เรียก show_transfer_curve 1 ครั้ง, exit 0 | VGS และ 8.000 ปรากฏ, show.call_count == 1, return code 0 (	est_interactive_transfer_only) | **PASS** |
| IA-02 | IDSS=8, VP=-4, points=201, Q=y, VDD=15, RD=2, RS=1 | Q: ID=2.000 mA, VGS=-2.000 V, Q status = OK | Q: ID=2.000 mA, VGS=-2.000 V, Q status = OK (	est_interactive_j4_reports_q_point) | **PASS** |
| IA-03 | เหมือน IA-02 แต่ VDD=6 | Q status = WARNING + saturation message, exit 0 | Q status = WARNING, WARNING: saturation model not applicable ..., exit 0 (	est_interactive_j5_warns) | **PASS** |
| IA-04a | VP=0 (หรือ invalid required field) | ERROR, exit 2 | ERROR: VP must be less than 0 V for an N-channel JFET, exit 2 (	est_interactive_invalid_vp_exits_two) | **PASS** |
| IA-04b | IDSS=bc (non-numeric) | ERROR, exit 2 | ERROR: ..., exit 2 (	est_interactive_non_numeric_exits_two) | **PASS** |
| IA-04c | required field ว่าง | ERROR, exit 2 | ERROR: ...is required, exit 2 (	est_interactive_blank_required_field_exits_two) | **PASS** |
| IA-05 | matplotlib ไม่พร้อม | พิมพ์ตาราง/ตัวเลข, exit 0 | show_transfer_curve คืน False, ตารางยังพิมพ์, exit 0 (	est_interactive_show_unavailable_still_exits_zero) | **PASS** |

Full suite หลังเพิ่มโหมด interactive:
python -m unittest discover -s tests -v → **Ran 30 tests — OK**
