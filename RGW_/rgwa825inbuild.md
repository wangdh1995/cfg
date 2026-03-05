# RGW_A4825IN 配置文件的背景与生成原理解释
RGW_A825_IN 配置定义了 RDIU设备所需要接收的所有A825总线的设备与应用端口，同时定义了需要从A825消息转发到A664(A653协议)消息的数据发送定义，包括A664发送消息的所有通信信息，消息的长度、字段、格式以及其他一些参数等。

RGW_A825_IN配置文件的结构如下

``` xml
<RemoteGateway Name="RGW01_A825_In" Guid="acf425879-e530-4e6b-a99e-2dd3ec1eb561a" XsdVersion="1.0" Hardware="RDIU1" IpAddress="10.42.161.4">
  定义在RDIU1上的与A825端口通信的接收端口, pi=port in, 其他参数皆从ICD中对应发送消息的应用中提取
   <CANPort Name="pi_CCD_B_A825_Fault_Status_HF_CCD2" Guid="a64facf7b-58b3-475d-a04f-cb95bbbac37da" ActivityTimeout="6000" CANMessageProtocolType="Parametric"     Direction="Destination" MessageID="08480415" Physical="CCD2.p825_B" SamplePeriod="5">
      数据流引用，类似数据库表的索引，通过SrcGuid索引ICD中对应发送消息的应用接口文件中的 xml 配置数据节点
    <Dataflow_Ref SrcName="HF_CCD2.OP_CCD_B_A825_Fault_Status" SrcGuid="a7fc33612-4b3f-4a34-b2d4-8d7de545ef51a"/>
  </CANPort>
  A6664端口定义，定义接收到A825端口的数据时，应该发送给哪个A825设备，发送的数据参数即定义是什么，即协议转换的地方。可能涉及端口消息的合并（优化网络性能）。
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
        有时候 DS 下直接包含 A429 过来的整个 Word 字段，通常是直接提取自 ICD
        <A429Word Name="L013_TCAS_Display_Control" Guid="a732b979e-0c4e-4e9e-9a86-f74acc47de4ca" BitOffsetWithinDS="0">
          <DP Name="LABEL" Guid="aad0b3446-c15f-46bb-9f0b-5653803fe240a" BitOffsetWithinDS="0" DataFormatType="A429OCTLBL" Label="13" ParameterSize="8" PublishedLatency="220" TransmissionIntervalMinimum="200"/>
          <DP Name="SDI" Guid="a06e6bcf2-537c-4b55-aa8c-99e0b67f7d9aa" BitOffsetWithinDS="8" CodedSet="0=All Call;1=Captain;2=First Officer;3=Not Used" DataFormatType="A429SDI" ParameterSize="2" PublishedLatency="220" TransmissionIntervalMinimum="200">
            通常出现rp指向A429Word，word会整体拷贝，并判断word里的dp是否有对应的rp，只有其中几个DP字段具有对应RP，则需要把目的RP填在这里，作为索引，没有的话就没有
            <Gw_Pub_Ref DestName="HF_AHMUINSTANCE.Flash_Memory_Fault_ISIS" DestGuid="ae4bfcacc-69e8-4495-a580-54d224aacde8a"/>
          </DP>
          有时整个 A429Word 都有对应RP，则填在这里A429Word下，作为索引
          <Gw_Pub_Ref DestName="HF_GIPC_A664_CH4.RX_TCP3_GIPC_L013_TCAS_Display_Control" DestGuid="af721b096-823e-4c49-95cd-c441a2727bd8a"/>
          这个字段从名字就可知是拷贝过来A429的ICD源的索引
          <Copy_Ref SrcName="HF_TCP_3.po429_TX1_GEN_Msg_200_2.L013_TCAS_Display_Control" SrcGuid="a996b7f30-86f0-4355-bbc7-554c716ce934a"/>
        </A429Word>
      </DS>
      有可能有好几个DS，当端口信息进行打包合并时，DS中的定义其实与上述时一样的
      <DS Name="L016_TCAS_Mode_Control" Guid="ad9a586fd-6a19-4b81-a0e3-c5727f3e37eea" ByteOffsetFSF="5" ByteOffsetWithinMsg="12" DataSetSize="4" DsDataProtocolType="Parametric data">
          <DP Name="LABEL" Guid="aa4687a08-5203-4adc-ac3b-aa6b523c5a23a" BitOffsetWithinDS="0" DataFormatType="A429OCTLBL" Label="16" ParameterSize="8" PublishedLatency="220" TransmissionIntervalMinimum="200"/>
          ...
      </DS>
      第三个数据DS，对应第一个FSS的三个DP字段
      <DS Name="L031_Beacon_Code" Guid="a58964395-6c75-405e-b658-e9152564ad2aa" ByteOffsetFSF="6" ByteOffsetWithinMsg="16" DataSetSize="4" DsDataProtocolType="Parametric data">
        <A429Word Name="L031_Beacon_Code" Guid="aef97f9e3-287d-4cec-a485-fce57560d056a" BitOffsetWithinDS="0">
          <DP Name="LABEL" Guid="a4363af4c-1a6f-4459-be93-824d9a4e33f0a" BitOffsetWithinDS="0" DataFormatType="A429OCTLBL" Label="31" ParameterSize="8" PublishedLatency="220" TransmissionIntervalMinimum="200"/>
          ...
        </A429Word>
      </DS>
    </A664Message>
    Gateway_Ref参数指向CANPort节点里定义的一个端口,有时会有多个Gateway_Ref，表明多个dp指向一个rp
    <Gateway_Ref SrcName="RGW01_A825_In.pi825_MKB_R_PilotInputs_HF_MKB1" SrcGuid="a402694bf-5467-400e-bbf8-38bfd644d4a0a"/>
    <Gateway_Ref SrcName="RGW15_A825_In.piCAN_GWIV_FWD_LAV_ID_Ext_HF_VFMD" SrcGuid="a820bfa3a-2053-456c-a85c-c97775fc6260a"/>
    <Gateway_Ref SrcName="RGW15_A825_In.piCAN_GWIV_AFT_GAL_ID_HF_VFMD" SrcGuid="a470ce2bc-d702-4811-9a00-934900d10f7fa"/>
  </HFQueuingPort>
```
