# RGW_AnalogIN 配置文件的背景与生成原理解释
RGW_Analog_IN 配置定义了 RDIU设备所需要接收的所有Analog总线的设备与应用端口，同时定义了需要从Analog消息转发到A664(A653协议)消息的数据发送定义，包括A664发送消息的所有通信信息，消息的长度、字段、格式以及其他一些参数等。

RGW_Analog_IN配置文件的结构如下

``` xml
<RemoteGateway Name="RGW01_Analog_In" Guid="acf425879-e530-4e6b-a99e-2dd3ec1eb561a" XsdVersion="1.0" Hardware="RDIU1" IpAddress="10.42.161.4">
  定义在RDIU1上的与Analog端口通信的接收端口, pi=port in, 其他参数皆从ICD中对应发送消息的应用中提取
    <AnalogPort Name="piANALOG_U1_40010_A03_HF_FWD_CED2" Guid="a29997930-eb6a-4af8-a943-f4882636f819a" Direction="Destination" Physical="RDIU_03.40010_A03" RIUTemplate="40010" SamplePeriod="5" UDC="Hw /a type=5;Software filter constant=1">
        数据流引用，类似数据库表的索引，通过SrcGuid索引ICD中对应发送消息的应用接口文件中的 xml 配置数据节点
    <Dataflow_Ref SrcName="HF_FWD_CED2.poANALOG_U1" SrcGuid="a03504b9d-c30f-4702-99d8-1813a02f4c4ba" />
  </AnalogPort>
  A6664端口定义，定义接收到Analog端口的数据时，应该发送给哪个Analog设备，发送的数据参数即定义是什么，即协议转换的地方。可能涉及端口消息的合并（优化网络性能）。
  <HFQueuingPort Name="HFQ12_O_HF_TCP_3_A664_po429_TX1_GEN_Msg_200_2_Port" Guid="ad104fcc2-306c-4e50-85a6-d25760144161a" Direction="Source" MessageSize="Undefined" Networks="Both" QueueLength="2" RefreshPeriod="200">
    目前一个A664端口下就只有一个消息。。比较简单，比较初级，也更加容易分辨。
    <A664Message Name="po429_TX1_GEN_Msg_200_2_Message" Guid="aca2f1780-58f4-45d8-a165-9f99f413dd17a" EdeEnable="True" MessageOverhead="32" MessagePad="0" MessageSize="20" MsgDataProtocolType="Parametric data" SubVLID="Undefined" TransmissionIntervalMinimum="200" VLID="Undefined" RequiredSubVLID="Undefined">
      DS 为 Dataset的缩写表明数据集定义
      <DS Name="FSS1" Guid="a5a64cd75-4b07-4858-a474-bbda81b74fdca" ByteOffsetFSF="0" ByteOffsetWithinMsg="4" DataSetSize="4" DsDataProtocolType="A664_FSS">
        DP 为 Data paramter 代表数据参数， FSS 是 Message 中数据 DS的分段信息
        <DP Name="FSB1" Guid="ad5998917-85fb-49f5-851e-095c19aeaa61a" BitOffsetWithinDS="24" DataFormatType="A664_FSB" ParameterSize="8"/>
        <DP Name="FSB2" Guid="a91a4601d-aaae-4630-b4b7-dc281a108c92a" BitOffsetWithinDS="16" DataFormatType="A664_FSB" ParameterSize="8"/>
        <DP Name="FSB3" Guid="a256c00aa-b887-44b3-a662-039452652fa6a" BitOffsetWithinDS="8" DataFormatType="A664_FSB" ParameterSize="8"/>
      </DS>
      <DS Name="L013_TCAS_Display_Control" Guid="a6af4217d-6566-4c0c-9053-8a27a31750f2a" ByteOffsetFSF="4" ByteOffsetWithinMsg="8" DataSetSize="4" DsDataProtocolType="Parametric data">
      有可能有好几个DS
      <DS Name="L016_TCAS_Mode_Control" Guid="ad9a586fd-6a19-4b81-a0e3-c5727f3e37eea" ByteOffsetFSF="5" ByteOffsetWithinMsg="12" DataSetSize="4" DsDataProtocolType="Parametric data">
          <DP Name="LABEL" Guid="aa4687a08-5203-4adc-ac3b-aa6b523c5a23a" BitOffsetWithinDS="0" DataFormatType="A429OCTLBL" Label="16" ParameterSize="8" PublishedLatency="220" TransmissionIntervalMinimum="200"/>
              <Gw_Pub_Ref DestName="HF_AHMUINSTANCE.Flash_Memory_Fault_ISIS" DestGuid="ae4bfcacc-69e8-4495-a580-54d224aacde8a"/>
              <Gw_Pub_Ref DestName="HF_AHMUINSTANCE.FUEL_A_FuelLeftFuelSOVClosed" DestGuid="54d224aacde8a-69e8-4495-a580-ae4bfcacc"/>
          ...
      </DS>
      第三个数据DS，对应第一个FSS的三个DP字段
      <DS Name="L031_Beacon_Code" Guid="a58964395-6c75-405e-b658-e9152564ad2aa" ByteOffsetFSF="6" ByteOffsetWithinMsg="16" DataSetSize="4" DsDataProtocolType="Parametric data">
          <DP Name="LABEL" Guid="a4363af4c-1a6f-4459-be93-824d9a4e33f0a" BitOffsetWithinDS="0" DataFormatType="A429OCTLBL" Label="31" ParameterSize="8" PublishedLatency="220" TransmissionIntervalMinimum="200"/>
          ...
      </DS>
    </A664Message>
    Gateway_Ref参数指向CANPort节点里定义的一个端口,有时会有多个Gateway_Ref，表明多个dp指向一个rp
    <Gateway_Ref SrcName="RGW01_Analog_In.pi825_MKB_R_PilotInputs_HF_MKB1" SrcGuid="a402694bf-5467-400e-bbf8-38bfd644d4a0a"/>
    <Gateway_Ref SrcName="RGW01_Analog_In.piCAN_GWIV_FWD_LAV_ID_Ext_HF_VFMD" SrcGuid="a820bfa3a-2053-456c-a85c-c97775fc6260a"/>
    <Gateway_Ref SrcName="RGW01_Analog_In.piCAN_GWIV_AFT_GAL_ID_HF_VFMD" SrcGuid="a470ce2bc-d702-4811-9a00-934900d10f7fa"/>
  </HFQueuingPort>
```
