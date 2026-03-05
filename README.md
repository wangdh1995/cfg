# CARERI IMA 配置生成工具

CARERI IMA 配置生成工具通过 CARERI提供的 IMA ICD(Interface Control Document)文件,生成航电设备与应用的系统配置文件. 生成的文件包括交换机,终端,RDIU网关的网络通信与其自身的一些接口参数配置,大体包括物理层连接与应用层数据通信接口的配置.

工程以初版IMA配置生成工具(JAVA)为参照,用Python进行重写.
## 工程概览
### 工程文件架构:
* RGW_         - RGW 配置文件生成包  (RDIU上层应用配置)
* rgw_gen_v2.4 - 原版 RGW 配置生成工具(deprecated)
* ICDINFO_     - RDIU 配置文件生成包 (RDIU底层硬件配置)
* testme       - 单元测试与版本存档,也为文件生成目的文件夹

### 入口程序:
* rgw_main.py  - RGW 配置生成入口
* rdiuconfig_main.py - RDIU 配置生成入口
* install.bat/sh - 依赖库安装脚本




