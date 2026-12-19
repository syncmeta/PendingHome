"""Input and control area, executed in the design generator namespace."""
def control(ref,value,fp,x,y,nodes,pins=None):
    n=len(rows)-offset
    sx,sy=(1066.8,640.08) if ref=='U83' else (50.8+71.12*(n%16),690.88+30.48*(n//16))
    assert sy<821
    add(ref,value,fp,x,y,nodes.split(' '),sx,sy,pins.split() if pins else None)
offset=len(rows)
def header(n):
    return f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02}_P2.54mm_Vertical'
sot='Package_TO_SOT_SMD:'
c8='Capacitor_SMD:C_0805_2012Metric'
c12='Capacitor_SMD:C_1210_3225Metric'
control('J80','KF7.62-2P','cct:CONN-TH_KF7.62-2P',18,-35,'VIN_RAW GND')
control('F80','3557-2 + 0287015.PXCN','cct:FUSE-TH_4P-L19.8-W6.7_3557-2',17,-27,'VIN_RAW AFUSE')
control('Q80','IPB180P06P3-07',sot+'TO-263-2',14,-15,'REV_G AFUSE FUSED24','G D S')
control('D80','BZT52C12','Diode_SMD:D_SOD-123',26,-17,'FUSED24 REV_G','K A')
control('R500','10k',res,26,-13,'REV_G GND')
control('D81','SMCJ26A','Diode_SMD:D_SMC',34,-22,'FUSED24 GND','K A')
control('C500','100u 50V','Capacitor_SMD:CP_Elec_8x10.5',35,-11,'FUSED24 GND','P N')
control('U80','TPS54360B','Board:BuckEP',52,-23,'BOOT5 FUSED24 EN5 RT5 FB5 COMP5 GND SW5 GND','BOOT VIN EN RT FB COMP GND SW EP')
control('L80','SMDRI127-330MT','cct:IND-SMD_L12.3-W12.3',65,-29,'SW5 V5')
control('D82','SS36B','Diode_SMD:D_SMB',52,-31,'SW5 GND','K A')
for j,(value,fp,x,y,ns) in enumerate([
 ('1u 100V',c12,46,-21,'FUSED24 GND'),('1u 100V',c12,46,-17,'FUSED24 GND'),
 ('100n',cap,47,-26,'BOOT5 SW5'),('22u 16V',c12,75,-30,'V5 GND'),
 ('22u 16V',c12,75,-26,'V5 GND'),('33n',cap,59,-9,'RC5 GND'),
 ('120p',cap,55,-9,'COMP5 GND'),('10u 10V',c8,77,-20,'V5 GND'),
 ('22u 16V',c12,92,-20,'V3P3 GND')]):
 control('C'+str(501+j),value,fp,x,y,ns)
for j,(v,ns) in enumerate([('200k','RT5 GND'),('590k','FUSED24 EN5'),('40k2','EN5 GND'),('97k6','V5 FB5'),('18k2','FB5 GND'),('4k75','COMP5 RC5')]):
 control('R'+str(501+j),v,res,47+4*(j%3),-14+3*(j//3),ns)
control('U81','TLV1117LV33DCYR',sot+'SOT-223-3_TabPin2',85,-20,'GND V3P3 V5','GND OUT IN')
control('U82','TCA9535','Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',87,-8,
 ' GND GND REQ1 REQ2 REQ3 REQ4 REQ5 REQ6   GND TRIP1 TRIP2 TRIP3 TRIP4 TRIP5 TRIP6 SAFE MAIN_EN GND SCL SDA V3P3',
 'INT A1 A2 P00 P01 P02 P03 P04 P05 P06 P07 GND P10 P11 P12 P13 P14 P15 P16 P17 A0 SCL SDA VDD')
control('U83','ESP32-WROOM-32E','Board:WROOM32E',126,-37,
 'GND V3P3 MCU_EN WALL3 WALL4 WALL1 WALL2 SDA SCL CWPWM6 HEART RUN_CMD CWPWM2  WWPWM1 GND       WWPWM6  BOOT0 CWPWM1 WWPWM2 CWPWM3  WWPWM3 CWPWM4  WWPWM4 RX TX CWPWM5 WWPWM5 GND GND',
 'GND VCC EN IO36 IO39 IO34 IO35 IO32 IO33 IO25 IO26 IO27 IO14 IO12 IO13 GND IO9 IO10 IO11 IO6 IO7 IO8 IO15 IO2 IO0 IO4 IO16 IO17 IO5 IO18 IO19 NC IO21 RX TX IO22 IO23 GND EP')
control('C510','100n',cap,93,-10,'V3P3 GND')
control('C511','100n',cap,113,-42,'V3P3 GND')
control('C512','10u 10V',c8,113,-39,'V3P3 GND')
control('C513','1u X7R',c8,113,-35,'MCU_EN GND')
control('J81','UART_3V3',header(5),141,-39,'GND TX RX BOOT0 MCU_EN')
control('J82','DRY_CONTACT',header(5),97,-42,'GND WALL1 WALL2 WALL3 WALL4')
control('J83','ARM_CONTACT',header(3),145,-17,'V3P3 ARM_IN RESET_IN')
control('J84','NC_STOP',header(2),145,-6,'RUN_CMD RUN_IN')
for j,node in enumerate(['SDA','SCL','MCU_EN','BOOT0','WALL1','WALL2','WALL3','WALL4']):
 control('R'+str(510+j),'4k7' if j<2 else '10k',res,101+4*(j%2),-41+3*(j//2),'V3P3 '+node)
control('U84','74LVC2G17',sot+'SOT-23-6',131,-12,'ARM_IN GND RESET_IN REARM V3P3 MASTER_ARM','A1 GND A2 Y2 VCC Y1')
control('C514','100n',cap,126,-13,'V3P3 GND')
for j,node in enumerate(['ARM_IN','RESET_IN']):
 control('R'+str(520+j),'47k',res,137,-16+4*j,node+' GND')
 control('C'+str(515+j),'470n',c8,141,-16+4*j,node+' GND')
control('R522','10k',res,140,-5,'RUN_IN GND')
control('U85','74LVC1G08',sot+'SOT-23-5',132,-5,'RUN_IN POR_OK GND RUN_OK V3P3','A B GND Y VCC')
control('C517','100n',cap,127,-5,'V3P3 GND')
control('U86','SGM803B-TXN3LG_TR',sot+'SOT-23',118,-9,'GND POR_OK V3P3','GND RESET_N VCC')
control('R523','10k',res,123,-9,'V3P3 POR_OK')
control('C518','100n',cap,113,-9,'V3P3 GND')
control('R524','10k',res,139,-9,'RUN_CMD GND')
for j,(x,y) in enumerate([(4,-41),(146,-23),(4,114),(146,114)]):
 fp=k.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty','MountingHole_3.2mm_M3')
 fp.SetReference('H'+str(j+1))
 fp.SetFPID(k.LIB_ID('MountingHole','MountingHole_3.2mm_M3'))
 fp.SetPosition(vector(x,y))
 fp.SetAttributes(fp.GetAttributes()|k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
 board.Add(fp)
