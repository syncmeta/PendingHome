# PendingHome CCT 6CH · v2.2 EVT

**当前用于嘉立创国内询价和工程审核。暂缓五片全贴付款。** 尚无实板、厂商 DFM 或含损耗报价。保留 v2.1 作对照，旧版生产文件、旧版固件、上级目录的 v2 生成脚本不适用于本版。

- [下单前检查和首件验收](production/review.md) · [板面图](top.svg) · [安装孔定位](mounting.svg)
- [原理图](cct-22.kicad_sch) · [PCB](cct-22.kicad_pcb) · [新增保护及控制元件接线](protection.csv)
- 用 KiCad 9 打开 cct-22.kicad_pro，保留 PH.pretty、PH.kicad_sym 和相邻的 ../kicad-lib。安装 KiCad 标准库。protection.csv 只描述保护区域，完整物料以 production 下的 BOM 为准。

## 与 v2.1 的差异

1. U2.8 → D2.1 的 SW 中心线约 4.26 mm，原约 15 mm。D2 旋转 180°，阴极朝右。SW 全在顶层，D2 地侧加近端过孔。R64 移到反馈脚附近，FB 改走顶层，COMP 仍有背面走线。需要用示波器确认启动、尖峰和环路稳定性。
2. 新增 U23 [TI TCA9534PWR](https://www.ti.com/lit/ds/symlink/tca9534.pdf)，地址 0x20，J9 不可再接同址器件。P0–P5 有 10 kΩ 下拉，分别进入 U24、U25 的六个与门。每个与门另一端是硬件 LOAD_EN，输出经 330 Ω 到对应电子保险 SHDN。关闭某路即撤该路高边，其他路可继续亮。J12 断开仍能异步清除整组许可。
3. P6 读 LOAD_EN、P7 读 CLR_N。只能确认控制电平，不能确认电子保险已切断电流。GPIO27 仍是共用故障，无法自动定位支路。没有独立的失效安全接触器。J12 是功能停机接口，检修前切断外部供电并实测残压。高边撤销后 100 µF 与 4.7 kΩ 的空载理想放电时间常数为 0.47 s。
4. 盘中孔中心计数从 99 减至 67。U5 USB 信号脚、U2.7、D2.1 等已移出。保留热孔与三个接地孔，详见下单前检查。

## 固件和复测

使用 [cct-driver-v22.yaml](../../firmware/cct-driver-v22.yaml) 和同目录 protection-v22.h，禁止混刷旧固件。按 firmware/requirements.txt 安装 ESPHome 2026.7.4，把 secrets.yaml.example 复制为本机 secrets.yaml 并填入自己的配置。在 firmware 下运行：

```sh
esphome compile cct-driver-v22.yaml
g++ -std=c++17 -I. tests/protection-v22.cpp -o /tmp/cct-test22 && /tmp/cct-test22
```

开机禁用。人工开启许可且有开灯请求、采样有效时，先写零、配置方向和极性并回读，之后 ARM 才拉高。每路新使能等待至少 250 ms 才允许 PWM。关灯按目标状态立即撤高边，末段渐灭可能被截断。20 ms 周期核对输入和配置，失配或通信失败走 GPIO 撤许可并锁定。总线阻塞会延迟检测，不能取代硬件停机。共用支路告警时依靠 TPS26630 自身锁断，禁止新增使能，允许已开启的健康路继续运行。关输出许可、排障、合 J12、确认空载电流低于 0.3 A，人工复位后才再开启。

首板 PWM 上限 50%，冷白依次 0/60/120/180/240/300°，暖白各偏 180°。各 LEDC 定时器实际相位、同步和漂移须实测。按每路 2.92 A，理论六路平均约 8.76 A。11 A 告警、12 A 动态限幅、测得超过 13 A 停机。INA237 每秒读取，支路快速短路由硬件承担。

在本目录执行 `/usr/bin/python3 verify.py` 复查 KiCad DRC、XML、六路引脚、SW 层、装配位号和钻孔表。需要 pcbnew 及 kicad-cli。检查只覆盖当前导出物的部分属性。改版后重导全部文件并重新厂审。
