# JFET Analyzer — Lab 05

โปรแกรม Python สำหรับวิเคราะห์ **N-channel JFET** ตามแบบจำลอง Shockley ในย่าน DC:
สร้าง Transfer Characteristic `ID–VGS` และหา **Self-Bias Q-point** พร้อมตรวจว่าจุดทำงานอยู่ในย่านอิ่มตัวหรือไม่

โปรเจกต์นี้เป็นงานเดี่ยว Lab 05 ของ ENG29 2121 และเป็น Repository ใหม่แยกจาก BJT Simulator เดิม

## Scope

- N-channel JFET หนึ่งชนิด
- DC Transfer Characteristic ตาม Shockley
- DC Self-Bias และการตรวจ Operating Region
- หน่วยที่ใช้ตลอดทั้งระบบ: **mA, kΩ, V** (`V = mA × kΩ`)
- ค่าเริ่มต้นที่ใช้ในใบงาน: `IDSS = 8 mA`, `VP = −4 V`, `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`

## Requirements

- Python 3.12 (ใช้ Standard Library เป็นหลัก)
- `matplotlib` สำหรับสร้างกราฟ PNG

```bash
python -m pip install matplotlib
```

## Install and run

```bash
git clone https://github.com/B6807757/jfet-analyzer.git
cd jfet-analyzer
python -m pip install matplotlib
```

รันจาก root ของ repository ด้วยคำสั่ง `python -m src.cli ...`

### 1) Transfer point

```bash
python -m src.cli transfer --idss 8 --vp -4 --vgs 0
```

ตัวอย่างผล:

```text
VGS = 0.000 V | ID = 8.000 mA | status = valid
```

### 2) Transfer curve + Q-point on the same graph

```bash
python -m src.cli curve --idss 8 --vp -4 --points 201 --vdd 15 --rd 2 --rs 1 --output outputs/transfer_curve.png
```

ผลลัพธ์:

- พิมพ์ตาราง `VGS (V) | ID (mA) | status`
- สร้าง `outputs/transfer_curve.png` โดยแกน X คือ `VGS (V)` และแกน Y คือ `ID (mA)`
- ถ้าใส่ `--vdd --rd --rs` ครบ จะทำเครื่องหมาย Q-point บนกราฟเดียวกัน

### 3) Self-Bias Q-point

```bash
python -m src.cli bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

ตัวอย่างผล:

```text
IDQ = 2.000 mA
VGSQ = -2.000 V
VD = 11.000 V
VS = 2.000 V
VDSQ = 9.000 V
status = OK
Q-point is in saturation
```

### 4) Low-supply warning case

```bash
python -m src.cli bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

กรณีนี้ยังคำนวณ Q-point ได้ แต่ `VDSQ = 0 V` ไม่ผ่านเงื่อนไข `VDS ≥ VGS − VP` จึงแสดง:

```text
status = WARNING
WARNING: saturation model not applicable (VDS < VGS - VP)
```

### 5) Interactive mode (กรอกค่าแล้วกราฟเด้งขึ้น)

```bash
python -m src.cli interactive
```

โปรแกรมจะถามทีละค่า: `IDSS (mA)` → `VP (V)` → `Points [201]` → `Include self-bias Q-point? (y/N)` (ถ้าตอบ `y` จะถาม `VDD`, `RD`, `RS` เพิ่ม)  
แล้วพิมพ์ตาราง Transfer + Q-point และ**เปิดหน้าต่างกราฟ `ID (mA)` vs `VGS (V)`** ให้ทันที (ไม่เขียนทับ `outputs/transfer_curve.png`)

ตัวอย่าง:
```text
IDSS (mA): 8
VP (V): -4
Points [201]: 201
Include self-bias Q-point? (y/N): y
VDD (V): 15
RD (kOhm): 2
RS (kOhm): 1
```

> ถ้าไม่มี matplotlib โปรแกรมยังพิมพ์ตารางตัวเลขให้และแจ้งวิธีติดตั้ง (exit 0)

## Model rules

- ใช้ `ID = IDSS(1 − VGS/VP)²` เฉพาะ `VP < VGS ≤ 0` และ `VP < 0`
- `VGS ≤ VP` → `cutoff`, `ID ≈ 0`
- `VGS > 0` → ปฏิเสธ เพราะ gate forward bias และ AC/สัญญาณขนาดเล็กอยู่นอก Scope
- Self-bias: `VGS = −ID·RS`, `VD = VDD − ID·RD`, `VDS = VDD − ID(RD + RS)`
- หา root ด้วย bisection ในช่วง `ID ∈ [0, |VP|/RS]` แล้วตรวจ `VDS ≥ VGS − VP`
- Input ผิดหรืออยู่นอกแบบจำลองจะ exit code `2`; กรณี `WARNING` ยัง exit `0` เพราะคำนวณครบแต่ผลไม่ผ่านเงื่อนไข

## Test

```bash
python -m unittest discover -s tests -v
```

ชุดทดสอบ 30 tests ครอบคลุม J1–J6, boundary `VGS = VP`, non-finite inputs, `points < 2`, การเลือก physical root, `RS = 0`, Q-point status บน `curve`, interactive mode (IA-01…IA-05), และกรณีไม่มี matplotlib

## Project structure

```text
jfet-analyzer/
├── README.md
├── src/
│   ├── __init__.py
│   ├── cli.py           # argparse + exit codes
│   ├── jfet_model.py    # Shockley transfer model
│   ├── plotting.py      # PNG plot
│   └── self_bias.py     # bisection + saturation check
├── tests/
│   ├── test_cli.py
│   ├── test_jfet_model.py
│   ├── test_plotting.py
│   └── test_self_bias.py
├── docs/
│   ├── ideas.md         # Before AI + AI Review
│   ├── design.md        # requirements, contract, architecture
│   └── validation.md    # J1–J6 evidence
└── outputs/
    └── transfer_curve.png
```

## Out of scope

- AC small-signal gain, Miller effect, frequency response
- การขยายสัญญาณจริงหรือการขับโหลด
- SPICE/ngspice, Flask/web UI, Playwright, GUI, MOSFET
- Breakdown, gate forward conduction, parasitic capacitance และการสลับขา D–S

เหตุผล: ใบงาน Lab 05 จำกัด Scope ให้ DC Transfer + Self-Bias ตามแบบจำลอง Shockley
