from xo.orm import Model, Optional, StringField, FloatField, IntegerField, ForeignKeyField

class LRUClass(Model):
    Name          = StringField()
    Guid          = StringField(primary_key=True)
    XsdVersion    = FloatField()
    ATA           = StringField()
    GEResponsible = Optional( StringField() )
    ESChannelType = Optional( StringField(re=r'Single|Dual') )
    ESHighIntegrity  = Optional( StringField(re=r'True|False') )
    ESMemory      = Optional( IntegerField() )
    ESTechLatencyRx  = Optional( FloatField() )
    ESTechLatencyTx  = Optional( FloatField() )
    ESTransmitPolicy = Optional( StringField() )
    ESVendor      = Optional( StringField() )
    ESVersion     = Optional( StringField() )
    GEResponsible = Optional( StringField(re=r'True|False') )
    Integrity     = Optional( StringField() )
    HighestHWIDAL = Optional( StringField(re=r'A|B|C|D') )
    MTBFBudgeted  = Optional( IntegerField() )
    VolumeBudgeted   = Optional( FloatField() )
    WeightBudgeted   = Optional( FloatField() )
    WeightEstimated  = Optional( FloatField() )
    DCPowerBudgeted  = Optional( IntegerField() )
    ThermalCoolingMethod = Optional( StringField() )
    DCCurrentBudgeted    = Optional( IntegerField() )

    class CANPhysPort(Model): 
        Name       = StringField()
        Guid       = StringField(primary_key=True)
        CANBitRate = StringField(re=r'(HIGH|LOW)')
        RIUSignalRedundancy = IntegerField()

    class AnalogPhysPort(Model):
        Name      = StringField()
        Guid      = StringField(primary_key=True)
        Direction = StringField(re=r'(Source|Destination)')
        RIUSignalRedundancy = IntegerField()
        AnalogPortType      = Optional( StringField() )
        Notes     = Optional( StringField() )

    class A429PhysPort(Model):
        Name      = StringField()
        Guid      = StringField(primary_key=True)
        BitRate   = StringField(re=r'(HIGH|LOW)')
        Direction = StringField(re=r'(Source|Destination)')
        RIUSignalRedundancy = IntegerField()
        Notes     = Optional( StringField() )

    class PwrPhysPort(Model):
        Name      = StringField()
        Guid      = StringField(primary_key=True)
        PowerType = Optional( StringField() )
        Notes     = Optional( StringField() )
        PowerSupply = Optional( (StringField(re=r'True|False')) )

    class AesPhysPort(Model):
        Name    = StringField(re=r'(A|B)')
        Guid    = StringField(primary_key=True)
        Medium  = StringField(re=r'COPPER')
        Network = StringField(re=r'(A|B)')
        Speed   = IntegerField(r=lambda v: v == 10 or v == 100)
        State   = StringField(re=r'(ON|OFF)')

    class EthernetPhysPort(Model):
        Name  = StringField()
        Guid  = StringField(primary_key=True)
        Speed = IntegerField(r=lambda v: v == 10 or v == 100)


class LRU(Model):
    Name        = StringField()
    Guid        = StringField(primary_key=True)
    NameDef     = StringField()
    GuidDef     = StringField()
    XsdVersion  = StringField()
    ATA         = Optional( StringField() )
    ButtockLine = Optional( StringField() )
    StationLine = Optional( StringField() )
    WaterLine   = Optional( StringField() )
    GEResponsible      = Optional( StringField(re=r'(True|False)'))
    EdeSubscriberIndex = Optional( IntegerField() )
    EquipmentPosition  = Optional( IntegerField() )
    HwTableBankIndex   = Optional( IntegerField() )
    ChangeAuthority    = Optional( StringField() )
    Notes              = Optional( StringField() )
    ESTransmitPolicy   = Optional( StringField() )

    classDef    = ForeignKeyField('LRUClass')

    class AnalogPhysPort(Model):
        Name    = StringField()
        Guid    = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        Notes   = Optional( StringField() )

        classDef    = ForeignKeyField('LRUClass.AnalogPhysPort')

    class CANPhysPort(Model):
        Name    = StringField()
        Guid    = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()

        classDef    = ForeignKeyField('LRUClass.CANPhysPort')

    class A429PhysPort(Model):
        Name    = StringField()
        Guid    = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        Notes    = Optional( StringField() )

        classDef    = ForeignKeyField('LRUClass.A429PhysPort')

    class PwrPhysPort(Model):
        Name    = StringField()
        Guid    = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()

        classDef    = ForeignKeyField('LRUClass.PwrPhysPort')

    class Loc_Ref(Model):
        SrcName   = StringField()
        SrcGuid   = StringField(primary_key=True)
        ChangeAuthority = Optional( StringField() )

    class Aggregation_Ref(Model):
        ParentName  = StringField()
        ParentGuid  = StringField(primary_key=True)
        ParentUsrId = StringField()

    class AesPhysPort(Model):
        Name    = StringField(re=r'(A|B)')
        Guid    = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        #TODO: REG EXP 
        MACAddress = StringField()
        MDIOPreamble = StringField()

        classDef    = ForeignKeyField('LRUClass.AesPhysPort')

    class EthernetPhysPort(Model):
        Name    = StringField()
        Guid    = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()

        classDef    = ForeignKeyField('LRUClass.EthernetPhysPort')


class HostedFunctionClass(Model):
    Name       = StringField()
    Guid       = StringField(primary_key=True)
    XsdVersion = FloatField()
    ATA        = StringField()
    PartitionId = Optional( IntegerField() )
    IDAL       = Optional( StringField(re=r'D'))

    class CANPort(Model):
        Name          = StringField()
        Guid          = StringField(primary_key=True)
        ActivityTimeout = Optional( IntegerField() )
        CANMessageProtocolType = StringField(re=r'(Parametric)')
        Direction     = StringField(re=r'(Source|Destination)')
        RefreshPeriod = Optional( FloatField() )
        SamplePeriod  = Optional( IntegerField() )
        PartitionId   = Optional( IntegerField() )

        class CANMessage(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            MessageSize   = IntegerField()
            TransmissionIntervalMinimum = IntegerField()

            class DP(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                BitOffsetWithinDS = IntegerField()
                DataFormatType    = StringField()
                OneState      = Optional( StringField() )
                ParameterSize = IntegerField()
                PublishedLatency  = IntegerField()
                TransmissionIntervalMinimum = IntegerField()
                ZeroState     = Optional( StringField() )
                FullScaleRngMax = Optional( FloatField() )
                FullScaleRngMin = Optional( FloatField() )
                FuncRngMax = Optional( FloatField() )
                FuncRngMin = Optional( FloatField() )
                Units      = Optional( StringField() )
                CodedSet   = Optional( StringField() )
                Label      = Optional( IntegerField() )

            class RP(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                BitOffsetWithinDS = Optional( IntegerField() )
                DataFormatType    = StringField()
                ParameterSize = IntegerField()
                SysLatencyWCLimit = IntegerField()

            class A429Word(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                BitOffsetWithinDS = IntegerField()

                class DP(Model):
                    Name       = StringField()
                    Guid       = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType    = StringField()
                    CodedSet   = Optional( StringField() )
                    Label      = Optional( IntegerField() )
                    ParameterSize     = IntegerField()
                    TransmissionIntervalMinimum = Optional( FloatField() )
                    PublishedLatency  = Optional( IntegerField() )
                    LsbRes     = Optional( FloatField() )
                    Multiplier = Optional( FloatField())

        class RP(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                BitOffsetWithinDS  = Optional( IntegerField() )
                DataFormatType     = StringField()
                ParameterSize = IntegerField()
                SysLatencyWCLimit  = IntegerField()
                BitOffsetWithinMsg = Optional( IntegerField() )
                Multiplier = Optional( FloatField())
                
    class AnalogPort(Model):
        Name          = StringField()
        Guid          = StringField(primary_key=True)
        Direction     = StringField(re=r'(Source|Destination)')
        RefreshPeriod = Optional( IntegerField() )
        RIUTemplate   = IntegerField()
        UDC           = StringField()
        SamplePeriod  = Optional( IntegerField() )

        class AnalogDiscreteParameter(Model):
            Name  = StringField()
            Guid  = StringField(primary_key=True)
            PublishedLatency = FloatField()
            Notes = Optional( StringField() )
            HighState = Optional( StringField() ) 
            LowState = Optional( StringField() ) 

            class DP(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                BitOffsetWithinDS = Optional( IntegerField() )
                DataFormatType    = StringField(re=r'(DIS|PAD|SINT)')
                ParameterSize = IntegerField()
                RIULabel      = StringField(re=r'(a)')
                TransmissionIntervalMinimum = Optional( FloatField() )
                PublishedLatency  = Optional( IntegerField() )
                OneState   = Optional( StringField() )
                ZeroState  = Optional( StringField() )
                Notes      = Optional( StringField() )

        class AnalogSignalParameter(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            PublishedLatency = IntegerField()
            ElecValueMax  = Optional( IntegerField() )
            ElecValueMin  = Optional( IntegerField() )
            FuncRngMax = Optional( IntegerField() )
            FuncRngMin = Optional( IntegerField() )
            PinCount   = Optional( IntegerField() )
            SignalType = Optional( StringField() )
            Units      = Optional( StringField() )

            class DP(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                BitOffsetWithinDS = Optional( IntegerField() )
                DataFormatType    = StringField()
                ParameterSize = IntegerField()
                RIULabel      = StringField(re=r'(a|b)')
                PublishedLatency  = Optional( IntegerField() )
                FuncRngMax = Optional( FloatField() )
                FuncRngMin = Optional( FloatField() )

        class RP(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            BitOffsetWithinDS = Optional( IntegerField() )
            DataFormatType    = StringField()
            ParameterSize = IntegerField()
            SysLatencyWCLimit = IntegerField()
            Multiplier    = Optional( FloatField() )
            Label         = Optional( IntegerField() )
            LsbRes        = Optional( FloatField() )
            BitOffsetWithinMsg = Optional( IntegerField() )

    class A429Port(Model):
        Name          = StringField()
        Guid          = StringField(primary_key=True)
        Direction     = StringField(re=r'(Source|Destination)')
        SamplePeriod  = Optional( IntegerField() )
        ActivityTimeout  = Optional( IntegerField() )
        RefreshPeriod = Optional( IntegerField() )
        

        class RP(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            BitOffsetWithinDS  = Optional( IntegerField() )
            BitOffsetWithinMsg = Optional( IntegerField() )
            DataFormatType     = StringField()
            ParameterSize = IntegerField()
            SysLatencyWCLimit  = IntegerField()
            Label         = IntegerField()
            LsbRes        = Optional( FloatField() )
            Multiplier    = Optional( FloatField() )
            SDIExpected   = Optional( IntegerField() )
            Notes         = Optional( StringField() )

        class A429Channel(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            A429ProtocolType = StringField()
            TransmissionIntervalMinimum = FloatField()
            Notes         = Optional( StringField() )
            
            class A429Word(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                Notes         = Optional( StringField() )

                class DP(Model):
                    Name       = StringField()
                    Guid       = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType    = StringField()
                    CodedSet   = Optional( StringField() )
                    Label      = Optional( IntegerField() )
                    ParameterSize     = IntegerField()
                    RIULabel   = Optional( StringField(re=r'(a)') )
                    FullScaleRngMax   = Optional( FloatField() )
                    FullScaleRngMin   = Optional( FloatField() )
                    FuncRngMax = Optional( FloatField() )
                    FuncRngMin = Optional( FloatField() ) 
                    ZeroState  = Optional( StringField() )
                    TransmissionIntervalMinimum = Optional( FloatField() )
                    PublishedLatency  = Optional( IntegerField() )
                    OneState   = Optional( StringField() )
                    LsbRes     = Optional( FloatField() )
                    Units      = Optional( StringField() )
                    Multiplier = Optional( FloatField())
                    Notes      = Optional( StringField() )

    class HFQueuingPort(Model):
        Name          = StringField()
        Guid          = StringField(primary_key=True)
        Direction     = StringField(re=r'(Source|Destination)')
        MessageSize   = Optional( IntegerField() )
        Networks      = StringField(re=r'(A|B|Both)')
        QueueLength   = IntegerField()
        SamplePeriod  = Optional( IntegerField() )
        RefreshPeriod = Optional( FloatField() )
        ActivityTimeout = Optional( IntegerField() )
        WKSPort       = Optional( StringField(re=r'(False|True)'))
        BitOffsetWithinMsg = Optional( IntegerField() )
        WKSMessageSize  = Optional( IntegerField() )
        WKSPortNumber = Optional( IntegerField() )
        ChangeAuthority = Optional( StringField() )

        class RP(Model):
            Name   = StringField()
            Guid   = StringField(primary_key=True)
            DataFormatType     = Optional( StringField() )
            ParameterSize      = Optional( IntegerField() )
            SysLatencyWCLimit  = Optional( IntegerField() )
            BitOffsetWithinMsg = Optional( IntegerField() )
            Notes  = Optional( StringField() )
            Label  = Optional( IntegerField() )
            SDIExpected        = Optional( IntegerField() )
            LsbRes = Optional( FloatField() )
            Multiplier         = Optional( FloatField())
        
        class A664Message(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            EdeEnable     = StringField(re=r'(True|False)')
            MessageOverhead = IntegerField()
            MessagePad    = IntegerField()
            MessageSize   = IntegerField()
            TransmissionIntervalMinimum = FloatField()
            MsgDataProtocolType = StringField()
            Notes         = Optional( StringField() )

            class DS(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                ByteOffsetFSF = Optional( IntegerField() )
                ByteOffsetWithinMsg = IntegerField()
                DataSetSize   = IntegerField()
                DsDataProtocolType = StringField()
                Notes         = Optional( StringField() )

                class DP(Model):
                    Name       = StringField()
                    Guid       = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType    = StringField()
                    CodedSet   = Optional( StringField() )
                    ParameterSize     = IntegerField()
                    OneState   = Optional( StringField() )
                    ZeroState  = Optional( StringField() )
                    PublishedLatency  = Optional( FloatField() )
                    TransmissionIntervalMinimum = Optional( FloatField() )
                    FullScaleRngMax   = Optional( FloatField() )
                    FullScaleRngMin   = Optional( FloatField() )
                    FuncRngMax = Optional( FloatField() )
                    FuncRngMin = Optional( FloatField() )
                    Units      = Optional( StringField() )
                    Notes      = Optional( StringField() ) 

                class A429Word(Model):
                    Name          = StringField()
                    Guid          = StringField(primary_key=True)
                    Notes         = Optional( StringField() )
                    BitOffsetWithinDS = IntegerField()
                    
                    class DP(Model):
                        Name       = StringField()
                        Guid       = StringField(primary_key=True)
                        BitOffsetWithinDS = IntegerField()
                        DataFormatType    = StringField()
                        CodedSet   = Optional( StringField() )
                        Label      = Optional( IntegerField() )
                        PublishedLatency  = Optional( FloatField() )
                        TransmissionIntervalMinimum = Optional( FloatField() )
                        ParameterSize     = IntegerField()
                        FullScaleRngMax   = Optional( FloatField() )
                        FullScaleRngMin   = Optional( FloatField() )
                        FuncRngMax = Optional( FloatField() )
                        FuncRngMin = Optional( FloatField() ) 
                        LsbRes     = Optional( FloatField() )
                        Units      = Optional( StringField() )
                        Multiplier = Optional( FloatField())
                        OneState   = Optional( StringField() )
                        ZeroState  = Optional( StringField() )
                        Notes      = Optional( StringField() )
                    
    class A664Message(Model):
        Name          = StringField()
        Guid          = StringField(primary_key=True)
        EdeEnable     = StringField(re=r'(True|False)')
        MessageOverhead = IntegerField()
        MessagePad    = IntegerField()
        MessageSize   = IntegerField()
        TransmissionIntervalMinimum = IntegerField()
        MsgDataProtocolType = StringField()

        class DS(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            ByteOffsetFSF = Optional( IntegerField() )
            ByteOffsetWithinMsg = IntegerField()
            DataSetSize   = IntegerField()
            DsDataProtocolType = StringField()

            class DP(Model):
                Name       = StringField()
                Guid       = StringField(primary_key=True)
                BitOffsetWithinDS = IntegerField()
                DataFormatType    = StringField()
                CodedSet   = Optional( StringField() )
                Label      = Optional( IntegerField() )
                ParameterSize     = IntegerField()
                TransmissionIntervalMinimum = Optional( FloatField() )
                PublishedLatency  = Optional( IntegerField() )

    class HFSamplingPort(Model):
        Name          = StringField()
        Guid          = StringField(primary_key=True)
        Direction     = StringField(re=r'(Source|Destination)')
        MessageSize   = Optional( IntegerField() )
        Networks      = StringField(re=r'(A|B|Both)')
        SamplePeriod  = Optional( IntegerField() )
        ActivityTimeout = Optional( IntegerField() )
        RefreshPeriod = Optional( FloatField() )
        Notes         = Optional( StringField() )
        ChangeAuthority = Optional( StringField() )

        class RP(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            BitOffsetWithinMsg = Optional( IntegerField() )
            DataFormatType     = Optional( StringField() )
            ParameterSize = Optional( IntegerField() )
            SysLatencyWCLimit  = Optional( IntegerField() )
            Label         = Optional( IntegerField() )
            LsbRes        = Optional( FloatField() )
            Multiplier    = Optional( FloatField() )
            SDIExpected   = Optional( IntegerField() )
            Notes         = Optional( StringField() )
            ChangeAuthority = Optional( StringField() )
        
        class A664Message(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            EdeEnable     = StringField(re=r'(True|False)')
            MessageOverhead = IntegerField()
            MessagePad    = IntegerField()
            MessageSize   = IntegerField()
            TransmissionIntervalMinimum = FloatField()
            MsgDataProtocolType = StringField()

            class DS(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                ByteOffsetFSF = Optional( IntegerField() )
                ByteOffsetWithinMsg = IntegerField()
                DataSetSize   = IntegerField()
                DsDataProtocolType = StringField()

                class DP(Model):
                    Name       = StringField()
                    Guid       = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType    = StringField()
                    CodedSet   = Optional( StringField() )
                    Label      = Optional( IntegerField() )
                    ParameterSize     = IntegerField()
                    FullScaleRngMax   = Optional( FloatField() )
                    FullScaleRngMin   = Optional( FloatField() )
                    FuncRngMax = Optional( FloatField() )
                    FuncRngMin = Optional( FloatField() ) 
                    ZeroState  = Optional( StringField() )
                    OneState   = Optional( StringField() )
                    TransmissionIntervalMinimum = Optional( FloatField() )
                    PublishedLatency  = Optional( IntegerField() )
                    LsbRes     = Optional( FloatField() )
                    Units      = Optional( StringField() )
                    Notes      = Optional( StringField() )
                    Multiplier = Optional( FloatField())

                class A429Word(Model):
                    Name          = StringField()
                    Guid          = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    Notes         = Optional( StringField() )
                    
                    class DP(Model):
                        Name       = StringField()
                        Guid       = StringField(primary_key=True)
                        BitOffsetWithinDS = IntegerField()
                        DataFormatType    = StringField()
                        CodedSet   = Optional( StringField() )
                        Label      = Optional( IntegerField() )
                        PublishedLatency  = Optional( IntegerField() )
                        TransmissionIntervalMinimum = Optional( FloatField() )
                        ParameterSize     = IntegerField()
                        FullScaleRngMax   = Optional( FloatField() )
                        FullScaleRngMin   = Optional( FloatField() )
                        FuncRngMax = Optional( FloatField() )
                        FuncRngMin = Optional( FloatField() ) 
                        LsbRes     = Optional( FloatField() )
                        Units      = Optional( StringField() )
                        Multiplier = Optional( FloatField())
                        ZeroState  = Optional( StringField() )
                        OneState   = Optional( StringField() )

                
class HostedFunction(Model):
    Name       = StringField()
    Guid       = StringField(primary_key=True)
    NameDef    = StringField()
    GuidDef    = StringField()
    XsdVersion = FloatField()
    Hardware   = StringField()
    IpAddress  = Optional( StringField() )
    PartitionId = Optional( IntegerField() )

    classDef = ForeignKeyField('HostedFunctionClass')

    class AnalogPort(Model):
        Name     = StringField()
        Guid     = StringField(primary_key=True)
        NameDef  = StringField()
        GuidDef  = StringField()
        Physical = StringField()

        classDef = ForeignKeyField('HostedFunctionClass.AnalogPort')

        class AnalogDiscreteParameter(Model):
            Name    = StringField()
            Guid    = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()
            Notes   = Optional( StringField() )

            classDef = ForeignKeyField('HostedFunctionClass.AnalogPort.AnalogDiscreteParameter')

            class DP(Model):
                Name    = StringField()
                Guid    = StringField(primary_key=True)
                NameDef = StringField()
                GuidDef = StringField()

                classDef = ForeignKeyField('HostedFunctionClass.AnalogPort.AnalogDiscreteParameter.DP')

        class AnalogSignalParameter(Model):
            Name    = StringField()
            Guid    = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()

            classDef = ForeignKeyField('HostedFunctionClass.AnalogPort.AnalogSignalParameter')

            class DP(Model):
                Name    = StringField()
                Guid    = StringField(primary_key=True)
                NameDef = StringField()
                GuidDef = StringField()

                classDef = ForeignKeyField('HostedFunctionClass.AnalogPort.AnalogSignalParameter.DP')


        class RP(Model):
            Name    = StringField()
            Guid    = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()
            SysLatencyWCLimit = Optional( IntegerField() )

            classDef = ForeignKeyField('HostedFunctionClass.AnalogPort.RP')

            class Pub_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

                srcObj  = ForeignKeyField(
                    ['HostedFunction.AnalogPort.AnalogDiscreteParameter.DP',
                     'HostedFunction.A429Port.A429Channel.A429Word.DP',
                     'HostedFunction.CANPort.CANMessage.DP',
                     'HostedFunction.HFSamplingPort.A664Message.DS.DP',
                     'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                     'A653ApplicationComponent.A653QueuingPort.A664Message.DS.DP'])

            class Emb_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)
        
        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

    class CANPort(Model):
        Name      = StringField()
        Guid      = StringField(primary_key=True)
        NameDef   = StringField()
        GuidDef   = StringField()
        MessageID = StringField()
        Physical  = StringField()

        classDef = ForeignKeyField('HostedFunctionClass.CANPort')

        class CANMessage(Model):
            Name    = StringField()
            Guid    = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()

            classDef = ForeignKeyField('HostedFunctionClass.CANPort.CANMessage')

            class DP(Model):
                Name    = StringField()
                Guid    = StringField(primary_key=True)
                NameDef = StringField()
                GuidDef = StringField()

                classDef = ForeignKeyField('HostedFunctionClass.CANPort.CANMessage.DP')

            class A429Word(Model):
                Name    = StringField()
                Guid    = StringField(primary_key=True)
                NameDef = StringField()
                GuidDef = StringField()

                classDef = ForeignKeyField('HostedFunctionClass.CANPort.CANMessage.A429Word')

                class DP(Model):
                    Name     = StringField()
                    Guid     = StringField(primary_key=True)
                    NameDef  = StringField()
                    GuidDef  = StringField()
                    CodedSet = Optional( StringField() )

                    classDef = ForeignKeyField('HostedFunctionClass.CANPort.CANMessage.A429Word.DP')

        class RP(Model):
            Name    = StringField()
            Guid    = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()

            classDef = ForeignKeyField('HostedFunctionClass.CANPort.RP')

            
            class Pub_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

                srcObj  = ForeignKeyField(
                    [
                     'HostedFunction.HFSamplingPort.A664Message.DS.A429Word.DP',
                     'HostedFunction.AnalogPort.AnalogDiscreteParameter.DP',
                     'HostedFunction.A429Port.A429Channel.A429Word.DP',
                     'HostedFunction.CANPort.CANMessage.DP',
                     'HostedFunction.HFSamplingPort.A664Message.DS.DP',
                     'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                     'A653ApplicationComponent.A653QueuingPort.A664Message.DS.DP'
                    ])

            class Emb_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)
        
        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

    class A429Port(Model):
        Name     = StringField()
        Guid     = StringField(primary_key=True)
        NameDef  = StringField()
        GuidDef  = StringField()
        Physical = StringField()

        classDef = ForeignKeyField('HostedFunctionClass.A429Port')

        class RP(Model):
            Name    = StringField()
            Guid    = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()
            SysLatencyWCLimit = Optional( IntegerField() )
            SDIExpected = Optional( IntegerField() )

            classDef = ForeignKeyField('HostedFunctionClass.A429Port.RP')


            class Pub_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

                srcObj  = ForeignKeyField(
                    [
                     'HostedFunction.AnalogPort.AnalogDiscreteParameter.DP',
                     'HostedFunction.AnalogPort.AnalogSignalParameter.DP',
                     'HostedFunction.A429Port.A429Channel.A429Word',
                     'HostedFunction.A429Port.A429Channel.A429Word.DP',
                     'HostedFunction.CANPort.CANMessage.DP',
                     'HostedFunction.CANPort.CANMessage.A429Word',
                     'HostedFunction.CANPort.CANMessage.A429Word.DP',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word.DP',
                     'HostedFunction.HFSamplingPort.A664Message.DS.DP',
                     'HostedFunction.HFSamplingPort.A664Message.DS.A429Word',
                     'HostedFunction.HFSamplingPort.A664Message.DS.A429Word.DP',
                     'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                     'HostedFunction.HFQueuingPort.A664Message.DS.A429Word',
                     'HostedFunction.HFQueuingPort.A664Message.DS.A429Word.DP',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word',
                     'A653ApplicationComponent.A653QueuingPort.A664Message.DS.A429Word.DP',
                    ])

            class Emb_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)
        
        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

        class A429Channel(Model):
            Name    = StringField()
            Guid    = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()

            classDef = ForeignKeyField('HostedFunctionClass.A429Port.A429Channel')


            class A429Word(Model):
                Name    = StringField()
                Guid    = StringField(primary_key=True)
                NameDef = StringField()
                GuidDef = StringField()

                classDef = ForeignKeyField('HostedFunctionClass.A429Port.A429Channel.A429Word')


                class DP(Model):
                    Name     = StringField()
                    Guid     = StringField(primary_key=True)
                    NameDef  = StringField()
                    GuidDef  = StringField()
                    CodedSet = Optional( StringField() )
                    Notes    = Optional( StringField() )

                    classDef = ForeignKeyField('HostedFunctionClass.A429Port.A429Channel.A429Word.DP')

    class HFSamplingPort(Model):
        Name     = StringField()
        Guid     = StringField(primary_key=True)
        NameDef  = StringField()
        GuidDef  = StringField()
        PathName = Optional( StringField() )
        EdeAgeMax = Optional( IntegerField() )
        EdeAgeValidation = Optional( StringField(re=r'True|False'))
        ChangeAuthority = Optional( StringField() )

        classDef = ForeignKeyField('HostedFunctionClass.HFSamplingPort')

        class RP(Model):
            Name     = StringField()
            Guid     = StringField(primary_key=True)
            NameDef  = StringField()
            GuidDef  = StringField()

            classDef = ForeignKeyField('HostedFunctionClass.HFSamplingPort.RP')


            class Pub_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

                srcObj  = ForeignKeyField(
                    [
                     'HostedFunction.AnalogPort.AnalogDiscreteParameter.DP',
                     'HostedFunction.AnalogPort.AnalogSignalParameter.DP',
                     'HostedFunction.A429Port.A429Channel',
                     'HostedFunction.A429Port.A429Channel.A429Word',
                     'HostedFunction.A429Port.A429Channel.A429Word.DP',
                     'HostedFunction.CANPort.CANMessage.DP',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word.DP',
                     'HostedFunction.HFSamplingPort.A664Message.DS.DP',
                     'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                     'HostedFunction.HFQueuingPort.A664Message.DS.A429Word.DP',
                     'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                     'RIUApplication.HFQueuingPort.A664Message.DS.DP',
                     'RIUApplication.HFSamplingPort.A664Message.DS.DP',
                     'SwitchApplication.HFQueuingPort.A664Message.DS.DP',
                     'SwitchApplication.HFSamplingPort.A664Message.DS.DP',
                    ])

            class Emb_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

        class A664Message(Model):
            Name     = StringField()
            Guid     = StringField(primary_key=True)
            NameDef  = StringField()
            GuidDef  = StringField()
            # subvlid = NA/number
            SubVLID  = StringField()
            VLID     = Optional( IntegerField() )

            classDef = ForeignKeyField('HostedFunctionClass.HFSamplingPort.A664Message')

            class DS(Model):
                Name     = StringField()
                Guid     = StringField(primary_key=True)
                NameDef  = StringField()
                GuidDef  = StringField()

                classDef = ForeignKeyField('HostedFunctionClass.HFSamplingPort.A664Message.DS')

                class DP(Model):
                    Name     = StringField()
                    Guid     = StringField(primary_key=True)
                    NameDef  = StringField()
                    GuidDef  = StringField()

                    classDef = ForeignKeyField('HostedFunctionClass.HFSamplingPort.A664Message.DS.DP')


                class A429Word(Model):
                    Name     = StringField()
                    Guid     = StringField(primary_key=True)
                    NameDef  = StringField()
                    GuidDef  = StringField()

                    classDef = ForeignKeyField('HostedFunctionClass.HFSamplingPort.A664Message.DS.A429Word')

                    class DP(Model):
                        Name     = StringField()
                        Guid     = StringField(primary_key=True)
                        NameDef  = StringField()
                        GuidDef  = StringField()
                        CodedSet = Optional( StringField() )

                        classDef = ForeignKeyField('HostedFunctionClass.HFSamplingPort.A664Message.DS.A429Word.DP')


    class HFQueuingPort(Model):
        Name     = StringField()
        Guid     = StringField(primary_key=True)
        NameDef  = StringField()
        GuidDef  = StringField()
        PathName = Optional( StringField() )
        ChangeAuthority = Optional( StringField() )

        classDef = ForeignKeyField('HostedFunctionClass.HFQueuingPort')


        class A664Message(Model):
            Name     = StringField()
            Guid     = StringField(primary_key=True)
            NameDef  = StringField()
            GuidDef  = StringField()
            SubVLID  = StringField()
            VLID     = Optional( IntegerField() )

            classDef = ForeignKeyField('HostedFunctionClass.HFQueuingPort.A664Message')


            class DS(Model):
                Name     = StringField()
                Guid     = StringField(primary_key=True)
                NameDef  = StringField()
                GuidDef  = StringField()

                classDef = ForeignKeyField('HostedFunctionClass.HFQueuingPort.A664Message.DS')


                class DP(Model):
                    Name     = StringField()
                    Guid     = StringField(primary_key=True)
                    NameDef  = StringField()
                    GuidDef  = StringField()

                    classDef = ForeignKeyField('HostedFunctionClass.HFQueuingPort.A664Message.DS.DP')


                class A429Word(Model):
                    Name     = StringField()
                    Guid     = StringField(primary_key=True)
                    NameDef  = StringField()
                    GuidDef  = StringField()

                    classDef = ForeignKeyField('HostedFunctionClass.HFQueuingPort.A664Message.DS.A429Word')


                    class DP(Model):
                        Name     = StringField()
                        Guid     = StringField(primary_key=True)
                        NameDef  = StringField()
                        GuidDef  = StringField()
                        CodedSet = Optional( StringField() )

                        classDef = ForeignKeyField('HostedFunctionClass.HFQueuingPort.A664Message.DS.A429Word.DP')


        class Ep_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

        class RP(Model):
            Name     = StringField()
            Guid     = StringField(primary_key=True)
            NameDef  = StringField()
            GuidDef  = StringField()

            classDef = ForeignKeyField('HostedFunctionClass.HFQueuingPort.RP')


            class Pub_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)
                srcObj  = ForeignKeyField(
                [
                    'HostedFunction.AnalogPort.AnalogDiscreteParameter.DP',
                    'HostedFunction.AnalogPort.AnalogSignalParameter.DP',
                    'HostedFunction.A429Port.A429Channel',
                    'HostedFunction.A429Port.A429Channel.A429Word',
                    'HostedFunction.A429Port.A429Channel.A429Word.DP',
                    'HostedFunction.CANPort.CANMessage.DP',
                    'HostedFunction.CANPort.CANMessage.A429Word',
                    'HostedFunction.CANPort.CANMessage.A429Word.DP',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word.DP',
                    'HostedFunction.HFSamplingPort.A664Message.DS.DP',
                    'HostedFunction.HFSamplingPort.A664Message.DS.A429Word',
                    'HostedFunction.HFSamplingPort.A664Message.DS.A429Word.DP',
                    'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                    'HostedFunction.HFQueuingPort.A664Message.DS.A429Word',
                    'HostedFunction.HFQueuingPort.A664Message.DS.A429Word.DP',
                    'A653ApplicationComponent.A653QueuingPort.A664Message.DS.DP',
                    'A653ApplicationComponent.A653QueuingPort.A664Message.DS.A429Word',
                    'A653ApplicationComponent.A653QueuingPort.A664Message.DS.A429Word.DP',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                    'RIUApplication.HFQueuingPort.A664Message.DS.DP',
                    'RIUApplication.HFSamplingPort.A664Message.DS.DP',
                    'SwitchApplication.HFQueuingPort.A664Message.DS.DP',
                    'SwitchApplication.HFSamplingPort.A664Message.DS.DP',
                ])

            class Emb_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

# 2019-09-03 09:44:22
class LogicalBuses(Model):
    XsdVersion = FloatField()

    class LB(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        PhysProtocolType = StringField(re=r'(Analog|CAN|A429|A664|Ethernet)')

        class Port_Ref(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)

class RemoteGateway(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    XsdVersion = FloatField()
    Hardware   = StringField()

    class HFQueuingPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Direction = StringField(re=r'(Source|Destination)')
        MessageSize = IntegerField()
        Networks = StringField(re=r'(Both)')
        QueueLength = IntegerField()
        RefreshPeriod = Optional( IntegerField() )
        ActivityTimeout = Optional( IntegerField() )
        PathName = Optional( StringField() )
        SamplePeriod = Optional( StringField() )

        class A664Message(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            EdeEnable = StringField()
            MessageOverhead = IntegerField()
            MessagePad = IntegerField()
            MessageSize = IntegerField()
            MsgDataProtocolType = StringField()
            SubVLID = StringField()
            TransmissionIntervalMinimum = StringField()
            VLID = StringField()

            class DS(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                ByteOffsetFSF = IntegerField()
                ByteOffsetWithinMsg = IntegerField()
                DataSetSize = IntegerField()
                DsDataProtocolType = StringField(re=r'(A664_FSS|Parametric data)')

                class A429Word(Model):
                    BitOffsetWithinDS = IntegerField()
                    Guid = StringField()
                    Name = StringField()

                    class Copy_Ref(Model):
                        SrcGuid = StringField()
                        SrcName = StringField()

                    class DP(Model):
                        BitOffsetWithinDS = IntegerField()
                        CodedSet = Optional(StringField())
                        DataFormatType = StringField()
                        FullScaleRngMax = Optional(StringField())
                        FullScaleRngMin = Optional(StringField())
                        FuncRngMax = Optional(StringField())
                        FuncRngMin = Optional(StringField())
                        Guid = StringField()
                        Label = Optional(IntegerField())
                        LsbRes = Optional(StringField())
                        Name = StringField()
                        OneState = Optional(StringField())
                        ParameterSize = IntegerField()
                        PublishedLatency = IntegerField()
                        TransmissionIntervalMinimum = IntegerField()
                        Units = Optional(StringField())
                        ZeroState = Optional(StringField())

                        class Gw_Pub_Ref(Model):
                            DestGuid = StringField()
                            DestName = StringField()
                            dstObj = ForeignKeyField(
                                [
                                    'A653ApplicationComponent.A653SamplingPort.RP',
                                    'A653ApplicationComponent.A653QueuingPort.RP',
                                    'A653ApplicationComponent.HFSamplingPort.RP',
                                    'A653ApplicationComponent.HFQueuingPort.RP',
                                    'HostedFunction.A653SamplingPort.RP',
                                    'HostedFunction.A653QueuingPort.RP',
                                    'HostedFunction.HFSamplingPort.RP',
                                    'HostedFunction.HFQueuingPort.RP',
                                    'HostedFunction.AnalogPort.RP',
                                ])

                    class Gw_Pub_Ref(Model):
                        DestGuid = StringField()
                        DestName = StringField()
                        dstObj = ForeignKeyField(
                            [
                                'A653ApplicationComponent.A653SamplingPort.RP',
                                'A653ApplicationComponent.A653QueuingPort.RP',
                                'A653ApplicationComponent.HFSamplingPort.RP',
                                'A653ApplicationComponent.HFQueuingPort.RP',
                                'HostedFunction.A653SamplingPort.RP',
                                'HostedFunction.A653QueuingPort.RP',
                                'HostedFunction.HFSamplingPort.RP',
                                'HostedFunction.HFQueuingPort.RP',
                                'HostedFunction.AnalogPort.RP',
                            ])

                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType = StringField()
                    ParameterSize = IntegerField()
                    TransmissionIntervalMinimum = Optional( IntegerField() )

                    class Copy_Ref(Model):
                        SrcGuid = StringField()
                        SrcName = StringField()

                    class Gw_Pub_Ref(Model):
                        DestGuid = StringField()
                        DestName = StringField()
                        dstObj = ForeignKeyField(
                            [
                                'A653ApplicationComponent.A653SamplingPort.RP',
                                'A653ApplicationComponent.A653QueuingPort.RP',
                                'A653ApplicationComponent.HFSamplingPort.RP',
                                'A653ApplicationComponent.HFQueuingPort.RP',
                                'HostedFunction.A653SamplingPort.RP',
                                'HostedFunction.A653QueuingPort.RP',
                                'HostedFunction.HFSamplingPort.RP',
                                'HostedFunction.HFQueuingPort.RP',
                                'HostedFunction.AnalogPort.RP',
                            ])

                class Copy_Ref(Model):
                    SrcName = StringField()
                    SrcGuid = StringField(primary_key=True)

                class Gw_Pub_Ref(Model):
                    DestName = StringField()
                    DestGuid = StringField(primary_key=True)
                    dstObj = ForeignKeyField(
                        [
                            'A653ApplicationComponent.A653SamplingPort.RP',
                            'A653ApplicationComponent.A653QueuingPort.RP',
                            'A653ApplicationComponent.HFSamplingPort.RP',
                            'A653ApplicationComponent.HFQueuingPort.RP',
                            'HostedFunction.A653SamplingPort.RP',
                            'HostedFunction.A653QueuingPort.RP',
                            'HostedFunction.HFSamplingPort.RP',
                            'HostedFunction.HFQueuingPort.RP',
                            'HostedFunction.AnalogPort.RP',
                        ])

        class Gateway_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
            srcObj = ForeignKeyField(
                [
                    'HostedFunction.HFQueuingPort',
                    'HostedFunction.HFSamplingPort',
                    'HostedFunction.A653QueuingPort',
                    'HostedFunction.A653SamplingPort',
                    'A653ApplicationComponent.HFQueuingPort',
                    'A653ApplicationComponent.HFSamplingPort',
                    'A653ApplicationComponent.A653QueuingPort',
                    'A653ApplicationComponent.A653SamplingPort',
                    'RIUApplication.HFQueuingPort',
                    'RIUApplication.HFSamplingPort',
                    'RIUApplication.A653QueuingPort',
                    'RIUApplication.A653SamplingPort',
                    'SwitchApplication.HFQueuingPort',
                    'SwitchApplication.HFSamplingPort',
                    'SwitchApplication.A653QueuingPort',
                    'SwitchApplication.A653SamplingPort',
                    'RemoteGateway.HFQueuingPort',
                    'RemoteGateway.HFSamplingPort',
                ])

    class HFSamplingPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Direction = StringField(re=r'(Source|Destination)')
        MessageSize = IntegerField()
        Networks = StringField(re=r'(Both)')
        RefreshPeriod = Optional( IntegerField() )
        ActivityTimeout = Optional( IntegerField() )
        PathName = Optional( StringField() )
        SamplePeriod = Optional( IntegerField() )


        class A664Message(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            EdeEnable = StringField()
            MessageOverhead = IntegerField()
            MessagePad = IntegerField()
            MessageSize = IntegerField()
            MsgDataProtocolType = StringField(re=r'(Parametric data)')
            SubVLID = StringField()
            TransmissionIntervalMinimum = IntegerField()
            VLID = StringField()

            class DS(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                ByteOffsetFSF = IntegerField()
                ByteOffsetWithinMsg = IntegerField()
                DataSetSize = IntegerField()
                DsDataProtocolType = StringField(re=r'(A664_FSS|Parametric data)')

                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType = StringField(re=r'(PAD|UINT|BLK|A664_FSB|BOOL|RESV|CHAR|SPAR|COD|DIS|SINT|UBNR|OPAQUE)')
                    ParameterSize = IntegerField()
                    TransmissionIntervalMinimum = Optional( IntegerField() )
                    RIULabel = Optional( StringField(re=r"(a|b)") )
                    CodedSet = Optional( StringField() )
                    Notes = Optional( StringField() )
                    OneState = Optional( StringField() )
                    ZeroState = Optional( StringField() )
                    FullScaleRngMax = Optional( FloatField() )
                    FullScaleRngMin = Optional( FloatField() )
                    FuncRngMax = Optional( FloatField() )
                    FuncRngMin = Optional( FloatField() )
                    Units = Optional( StringField(re=r'RPM'))
                    LsbRes = Optional( FloatField() )

                    class Gw_Pub_Ref(Model):
                        DestName = StringField()
                        DestGuid = StringField(primary_key=True)
                        dstObj = ForeignKeyField(
                            [
                                'A653ApplicationComponent.A653SamplingPort.RP',
                                'A653ApplicationComponent.A653QueuingPort.RP',
                                'A653ApplicationComponent.HFSamplingPort.RP',
                                'A653ApplicationComponent.HFQueuingPort.RP',
                                'HostedFunction.A653SamplingPort.RP',
                                'HostedFunction.A653QueuingPort.RP',
                                'HostedFunction.HFSamplingPort.RP',
                                'HostedFunction.HFQueuingPort.RP',
                                'HostedFunction.AnalogPort.RP',
                            ])

                    class Copy_Ref(Model):
                        SrcName = StringField()
                        SrcGuid = StringField(primary_key=True) 

                class A429Word(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()

                    class DP(Model):
                        Name = StringField()
                        Guid = StringField(primary_key=True)
                        BitOffsetWithinDS = IntegerField()
                        DataFormatType = StringField()
                        ParameterSize = IntegerField()
                        TransmissionIntervalMinimum = IntegerField()
                        CodedSet = Optional( StringField() )
                        OneState = Optional( StringField() )
                        ZeroState = Optional( StringField() )
                        Label = Optional( IntegerField() )
                        FullScaleRngMax = Optional( FloatField() )
                        FullScaleRngMin = Optional( FloatField() )
                        FuncRngMax = Optional( FloatField() )
                        FuncRngMin = Optional( FloatField() )
                        LsbRes = Optional( FloatField() )
                        Units = Optional( StringField() )
                        Notes = Optional( StringField() )
                        Multiplier = Optional( StringField() )
                        PublishedLatency = Optional( IntegerField() )

                        class Gw_Pub_Ref(Model):
                            DestName = StringField()
                            DestGuid = StringField(primary_key=True)
                            dstObj = ForeignKeyField(
                                [
                                    'A653ApplicationComponent.A653SamplingPort.RP',
                                    'A653ApplicationComponent.A653QueuingPort.RP',
                                    'A653ApplicationComponent.HFSamplingPort.RP',
                                    'A653ApplicationComponent.HFQueuingPort.RP',
                                    'HostedFunction.A653SamplingPort.RP',
                                    'HostedFunction.A653QueuingPort.RP',
                                    'HostedFunction.HFSamplingPort.RP',
                                    'HostedFunction.HFQueuingPort.RP',
                                    'HostedFunction.AnalogPort.RP',
                                ])

                    class Copy_Ref(Model):
                        SrcName = StringField()
                        SrcGuid = StringField(primary_key=True)

                    class Gw_Pub_Ref(Model):
                        DestName = StringField()
                        DestGuid = StringField(primary_key=True)
                        dstObj = ForeignKeyField(
                            [
                                'A653ApplicationComponent.A653SamplingPort.RP',
                                'A653ApplicationComponent.A653QueuingPort.RP',
                                'A653ApplicationComponent.HFSamplingPort.RP',
                                'A653ApplicationComponent.HFQueuingPort.RP',
                                'HostedFunction.A653SamplingPort.RP',
                                'HostedFunction.A653QueuingPort.RP',
                                'HostedFunction.HFSamplingPort.RP',
                                'HostedFunction.HFQueuingPort.RP',
                                'HostedFunction.AnalogPort.RP',
                            ])

                class Copy_Ref(Model):
                    SrcName = StringField()
                    SrcGuid = StringField(primary_key=True)

                class Gw_Pub_Ref(Model):
                    DestName = StringField()
                    DestGuid = StringField(primary_key=True)
                    dstObj = ForeignKeyField(
                        [
                            'A653ApplicationComponent.A653SamplingPort.RP',
                            'A653ApplicationComponent.A653QueuingPort.RP',
                            'A653ApplicationComponent.HFSamplingPort.RP',
                            'A653ApplicationComponent.HFQueuingPort.RP',
                            'HostedFunction.A653SamplingPort.RP',
                            'HostedFunction.A653QueuingPort.RP',
                            'HostedFunction.HFSamplingPort.RP',
                            'HostedFunction.HFQueuingPort.RP',
                            'HostedFunction.AnalogPort.RP',
                        ])
        
        class Gateway_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
            LatencyCritical = Optional( StringField(re=r'False'))

        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
            srcObj = ForeignKeyField(
                [
                    'HostedFunction.HFQueuingPort',
                    'HostedFunction.HFSamplingPort',
                    'HostedFunction.A653QueuingPort',
                    'HostedFunction.A653SamplingPort',
                    'A653ApplicationComponent.HFQueuingPort',
                    'A653ApplicationComponent.HFSamplingPort',
                    'A653ApplicationComponent.A653QueuingPort',
                    'A653ApplicationComponent.A653SamplingPort',
                    'RIUApplication.HFQueuingPort',
                    'RIUApplication.HFSamplingPort',
                    'RIUApplication.A653QueuingPort',
                    'RIUApplication.A653SamplingPort',
                    'SwitchApplication.HFQueuingPort',
                    'SwitchApplication.HFSamplingPort',
                    'SwitchApplication.A653QueuingPort',
                    'SwitchApplication.A653SamplingPort',
                    'RemoteGateway.HFQueuingPort',
                    'RemoteGateway.HFSamplingPort',
                ])

    class CANPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        CANMessageProtocolType = StringField(re=r'(Parametric)')
        Direction = StringField(re=r'Source|Destination')
        MessageID = StringField()
        Physical = StringField()
        RefreshPeriod = Optional( IntegerField() )
        ActivityTimeout = Optional( IntegerField() )
        SamplePeriod = Optional( IntegerField() )

        class CANMessage(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            MessageSize = IntegerField()
            TransmissionIntervalMinimum = IntegerField()
            
            class A429Word(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                BitOffsetWithinDS = IntegerField()

                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType = StringField(re=r'(A429OCTLBL|A429SDI|DIS|A429_SSM_DIS|A429PARITY|BOOL|PAD|BNR|A429_SSM_BNR|UBNR|BCD|A429_SSM_BCD|SPAR|COD)')
                    ParameterSize = IntegerField()
                    TransmissionIntervalMinimum = IntegerField()
                    CodedSet = Optional( StringField() )
                    OneState = Optional( StringField() )
                    ZeroState = Optional( StringField() )
                    Label = Optional( IntegerField() )
                    FullScaleRngMax = Optional( FloatField() )
                    FullScaleRngMin = Optional( FloatField() )
                    FuncRngMax = Optional( FloatField() )
                    FuncRngMin = Optional( FloatField() )
                    LsbRes = Optional( FloatField() )
                    Units = Optional( StringField() )
                    Notes = Optional( StringField() )
                    Multiplier = Optional( StringField() )
                    PublishedLatency = Optional( IntegerField() )

                    class Gw_Pub_Ref(Model):
                        DestName = StringField()
                        DestGuid = StringField(primary_key=True)

                class Copy_Ref(Model):
                    SrcName = StringField()
                    SrcGuid = StringField(primary_key=True)

            class DP(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                BitOffsetWithinDS = IntegerField()
                DataFormatType = StringField(re=r'(UINT|COD|PAD|SPAR|SINT|OPAQUE)')
                ParameterSize = IntegerField()
                TransmissionIntervalMinimum = IntegerField()
                CodedSet = Optional( StringField() )
                LsbRes = Optional( FloatField() )

                class Copy_Ref(Model):
                    SrcName = StringField()
                    SrcGuid = StringField(primary_key=True)

                class Gw_Pub_Ref(Model):
                    DestName = StringField()
                    DestGuid = StringField(primary_key=True)

        class Gateway_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
            LatencyCritical = Optional( StringField(re=r'(False)'))
        
        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

    class A429Port(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Direction = StringField(re=r'(Source|Destination)')
        Physical = StringField()
        RefreshPeriod = Optional( IntegerField() )
        SamplePeriod = Optional( IntegerField() )
        ActivityTimeout = Optional( IntegerField() )

        class A429Channel(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            A429ProtocolType = StringField(re=r'(Standard Compliant|Block-Oriented)')
            TransmissionIntervalMinimum = IntegerField()

            class A429Word(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)

                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType = StringField(re=r'(A429OCTLBL|A429SDI|PAD|UBNR|A429_SSM_BNR|A429PARITY|DIS|BCD|A429_SSM_BCD|COD|SPAR|A429_SSM_DIS|BOOL|BNR|ISO-5|RESV|A429_SSM_CUSTOM|UINT|SINT|OPAQUE)')
                    ParameterSize = IntegerField()
                    CodedSet = Optional( StringField() )
                    LsbRes = Optional( FloatField() )
                    Multiplier = Optional( FloatField() )
                    TransmissionIntervalMinimum = IntegerField()
                    Units = Optional( StringField() )
                    Label = Optional( IntegerField() )
                    FullScaleRngMax = Optional( FloatField() )
                    FullScaleRngMin = Optional( FloatField() )
                    FuncRngMax = Optional( FloatField() )
                    FuncRngMin = Optional( FloatField() )
                    OneState = Optional( StringField() )
                    ZeroState = Optional( StringField() )
                    Notes = Optional( StringField() )
                    RIULabel = Optional( StringField(re=r'(a|b)') )
                    PublishedLatency = Optional( IntegerField() )

                    class Gw_Pub_Ref(Model):
                        DestName = StringField()
                        DestGuid = StringField(primary_key=True)

                    class Copy_Ref(Model):
                        SrcName = StringField()
                        SrcGuid = StringField(primary_key=True)

                class Copy_Ref(Model):
                    SrcName = StringField()
                    SrcGuid = StringField(primary_key=True)

                class Gw_Pub_Ref(Model):
                    DestName = StringField()
                    DestGuid = StringField(primary_key=True)

            class Copy_Ref(Model):
                    SrcName = StringField()
                    SrcGuid = StringField(primary_key=True)

            class Gw_Pub_Ref(Model):
                    DestName = StringField()
                    DestGuid = StringField(primary_key=True)
        
        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

        class Gateway_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
            LatencyCritical = Optional( StringField(re=r'(False)'))
                
    class AnalogPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Direction = StringField(re=r'(Source|Destination)')
        Physical = StringField()
        RefreshPeriod = Optional( IntegerField() )
        RIUTemplate = StringField()
        UDC = StringField()
        SamplePeriod = Optional( IntegerField() )

        class Gateway_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
            LatencyCritical = Optional( StringField(re=r'False') )

        class Gw_Cmd_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
            CommandLabel = StringField(re=r'a')

        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

    class FeedbackData(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)

        class DP(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            DataFormatType = StringField(re=r'(A429OCTLBL|A429SDI|PAD|UBNR|A429_SSM_BNR|A429PARITY|DIS)')
            ParameterSize = IntegerField()
            RIULabel = StringField(re=r'(b|c|d)')

        class Gw_Fb_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)


class RIUClass(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    XsdVersion = FloatField()
    ATA = IntegerField()
    GEResponsible = Optional( StringField() )
    ESChannelType = StringField(re=r'Single')
    ESHighIntegrity = StringField(re=r'True')
    ESMemory = IntegerField()
    ESTechLatencyRx  = FloatField()
    ESTechLatencyTx  = FloatField()
    ESTransmitPolicy = StringField()
    ESVendor = StringField()
    ESVersion = StringField()
    Integrity = StringField()
    MaxDrift = IntegerField()
    RIUType = StringField(re=r'(RIU 303)')
    TS_RxLagError = IntegerField()
    TS_RxLeadError = IntegerField()
    TS_TxLagError = IntegerField()
    TS_TxLeadError = IntegerField()

    class AnalogPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Notes = StringField()
        AnalogPortType = Optional( StringField(re=r'Analog') )
        Direction = StringField(re=r'Destination')

    class AesPhysPort(Model):
        Name = StringField(re=r'(A|B)')
        Guid = StringField(primary_key=True)
        Medium = StringField(re=r'(COPPER)')
        Network = StringField(re=r'(A|B)')
        Speed = IntegerField(r=lambda v: v == 10 or v == 100)
        State = StringField(re=r'(ON)')

    class CANPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Notes = Optional( StringField() )
        CANBitRate = StringField(re=r'(HIGH|LOW|MED)')

    class A429PhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Notes = Optional( StringField() )
        BitRate = StringField(re=r'(HIGH|LOW)')
        Direction = StringField(re=r'(Destination|Source)')
    
    class AnalogPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Notes = Optional( StringField() )
        Direction = StringField(re=r'(Destination|Source)')
        AnalogPortType = Optional( StringField(re=r'(Analog)') )

    class PwrPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        PowerType = StringField(re=r'(28 V DC)')

        
class RIU(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    NameDef = StringField()
    GuidDef = StringField()
    XsdVersion = FloatField()
    EdeSubscriberIndex = IntegerField()
    EquipmentPosition = IntegerField()
    HwTableBankIndex = IntegerField()
    ReferenceDesignator = StringField()
    Resource = StringField()

    classDef = ForeignKeyField('RIUClass')


    class AnalogPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        TemplateInstance = Optional( StringField() )
        Notes = Optional( StringField() )
        HWIF = Optional( StringField() )

        classDef = ForeignKeyField('RIUClass.AnalogPhysPort')


    class AesPhysPort(Model):
        Name = StringField(re=r'(A|B)')
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        MACAddress = StringField()
        MDIOPreamble = StringField()
        TemplateInstance = StringField(re=r'(A|B)')

        classDef = ForeignKeyField('RIUClass.AesPhysPort')
    
    class CANPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        TemplateInstance = Optional( StringField() )
        Notes = Optional( StringField() )

        classDef = ForeignKeyField('RIUClass.CANPhysPort')

    class A429PhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        TemplateInstance = Optional( StringField() )
        Notes = Optional( StringField() )

        classDef = ForeignKeyField('RIUClass.A429PhysPort')

    class PwrPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()

        classDef = ForeignKeyField('RIUClass.PwrPhysPort')

    class Loc_Ref(Model):
        SrcName = StringField()
        SrcGuid = StringField(primary_key=True)

class RIUApplicationClass(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    XsdVersion = FloatField()
    ATA = IntegerField()
    IDAL = StringField(re=r'(A)')
    PartitionId = IntegerField()

    class HFQueuingPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        ActivityTimeout = Optional( IntegerField() )
        Direction = StringField(re=r'(Destination|Source)')
        MessageSize = IntegerField()
        Networks = StringField(re=r'(A|B|Both)')
        QueueLength = IntegerField()
        RefreshPeriod = Optional( IntegerField() )
        SamplePeriod = Optional( IntegerField() )
        WKSMessageSize = Optional( IntegerField() )
        WKSPort = Optional( StringField(re=r'(True|False)') )
        WKSPortNumber = Optional( IntegerField() )

        class RP(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            BitOffsetWithinMsg = IntegerField()
            DataFormatType = StringField(re=r'(COD|UINT|OPAQUE|BLK)')
            ParameterSize = IntegerField()
            SysLatencyWCLimit = IntegerField()
        
        class A664Message(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            EdeEnable     = StringField(re=r'(False|True)')
            MessageOverhead = IntegerField()
            MessagePad    = IntegerField()
            MessageSize   = IntegerField()
            TransmissionIntervalMinimum = FloatField()
            MsgDataProtocolType = StringField(re=r'(ARINC 624 Multicast|ARINC 615A|ICMP|SNMP Agent|Loopback Unicast)')

            class DS(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                BitOffsetWithinMsg = Optional( IntegerField() )
                ByteOffsetWithinMsg = Optional( IntegerField() )
                DataSetSize = IntegerField()
                DsDataProtocolType = StringField(re=r'(Parametric data)')

                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType = StringField(re=r'(UINT|OPAQUE|COD|BLK)')
                    CodedSet = Optional( StringField() )
                    ParameterSize = IntegerField()
                    PublishedLatency = IntegerField()
                    TransmissionIntervalMinimum = IntegerField()

    class HFSamplingPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Direction = StringField(re=r'(Source|Destination)')
        MessageSize = IntegerField()
        Networks = StringField(re=r'(A|B|Both)')
        RefreshPeriod = Optional( IntegerField() )
        SamplePeriod = Optional( IntegerField() )
        ActivityTimeout = Optional( IntegerField() )


        class A664Message(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            EdeEnable     = StringField(re=r'(False|True)')
            MessageOverhead = IntegerField()
            MessagePad    = IntegerField()
            MessageSize   = IntegerField()
            TransmissionIntervalMinimum = FloatField()
            MsgDataProtocolType = StringField(re=r'(Parametric data|TM Unicast)')

            class DS(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                BitOffsetWithinMsg = Optional( IntegerField() )
                ByteOffsetFSF = Optional( IntegerField() )
                ByteOffsetWithinMsg = Optional( IntegerField() )
                DataSetSize = IntegerField()
                DsDataProtocolType = StringField(re=r'(A664_FSS|Parametric data)')

                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType = StringField(re=r'(A664_FSB|SPAR|PAD|DIS|UINT|BLK)')
                    CodedSet = Optional( StringField() )
                    ParameterSize = IntegerField()
                    PublishedLatency = IntegerField()
                    TransmissionIntervalMinimum = IntegerField()

        class RP(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            BitOffsetWithinMsg = Optional( IntegerField() )
            DataFormatType = StringField(re=r'(ISO-5|DIS|OPAQUE|BLK)')
            ParameterSize = IntegerField()
            SysLatencyWCLimit = IntegerField()

    class GP(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        DataFormatType = StringField(re=r'(DIS|UINT|OPAQUE|SINT|CHAR)')
        ParameterSize = IntegerField()


class RIUApplication(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    NameDef = StringField()
    GuidDef = StringField()
    XsdVersion = FloatField()
    Hardware = StringField()
    IpAddress = StringField()

    classDef = ForeignKeyField('RIUApplicationClass')

    class HFQueuingPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        PathName = Optional( StringField() )
        EdeAgeMax = Optional( IntegerField() )
        EdeAgeValidation = Optional( StringField(re=r'(True)'))
        EventEnabled = Optional( StringField(re=r'(False)'))

        #
        classDef = ForeignKeyField('RIUApplicationClass.HFQueuingPort')

        class RP(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()

            #
            classDef = ForeignKeyField('RIUApplicationClass.HFQueuingPort.RP')

            class Pub_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

                srcObj  = ForeignKeyField(
                [
                    'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                    'A653ApplicationComponent.A653QueuingPort.A664Message.DS.DP',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                    'RIUApplication.HFQueuingPort.A664Message.DS.DP',
                ])

        class A664Message(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()
            SubVLID = IntegerField(r= lambda v: 0 <= v <= 3)
            VLID = IntegerField()

            #
            classDef = ForeignKeyField('RIUApplicationClass.HFQueuingPort.A664Message')

            class DS(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                NameDef = StringField()
                GuidDef = StringField()

                #
                classDef = ForeignKeyField('RIUApplicationClass.HFQueuingPort.A664Message.DS')

                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    NameDef = StringField()
                    GuidDef = StringField()

                    #
                    classDef = ForeignKeyField('RIUApplicationClass.HFQueuingPort.A664Message.DS.DP')

        class Ep_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
        
        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

    class HFSamplingPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        EdeAgeMax = Optional( IntegerField() )
        EdeAgeValidation = Optional( StringField(re=r'(True)'))
        EventEnabled = Optional( StringField(re=r'(False)'))
        PathName = Optional( StringField() )

        # class definition
        classDef = ForeignKeyField('RIUApplicationClass.HFSamplingPort')

        class DS(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()

            classDef = ForeignKeyField('RIUApplicationClass.HFSamplingPort.DS')

            class DP(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                NameDef = StringField()
                GuidDef = StringField()

                classDef = ForeignKeyField('RIUApplicationClass.HFSamplingPort.DS.DP')

                class Copy_Ref(Model):
                    SrcName = StringField()
                    SrcGuid = StringField(primary_key=True)

        class A664Message(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()
            SubVLID = IntegerField(r= lambda v: 0 <= v <= 3)
            VLID = IntegerField()

            classDef = ForeignKeyField('RIUApplicationClass.HFSamplingPort.A664Message')

            class DS(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                NameDef = StringField()
                GuidDef = StringField()

                classDef = ForeignKeyField('RIUApplicationClass.HFSamplingPort.A664Message.DS')


                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    NameDef = StringField()
                    GuidDef = StringField()
    
                    classDef = ForeignKeyField('RIUApplicationClass.HFSamplingPort.A664Message.DS.DP')


                    class Copy_Ref(Model):
                        SrcName = StringField()
                        SrcGuid = StringField(primary_key=True)

        class RP(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            NameDef = StringField()
            GuidDef = StringField()

            classDef = ForeignKeyField('RIUApplicationClass.HFSamplingPort.RP')

            class Pub_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

                srcObj  = ForeignKeyField(
                [
                    'HostedFunction.HFSamplingPort.A664Message.DS.DP',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                ])

            class Emb_Ref(Model):
                SrcName = StringField()
                SrcGuid = StringField(primary_key=True)

        class Reversion_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

        class Dataflow_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)

        class Gateway_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)
            LatencyCritical = StringField(re=r'(False)')

    class GP(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()

        classDef = ForeignKeyField('RIUApplicationClass.GP')

        class Copy_Ref(Model):
            SrcName = StringField()
            SrcGuid = StringField(primary_key=True)


class ACSClass(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    XsdVersion = FloatField()
    ATA = IntegerField()
    Network = StringField(re=r'(A|B)')

    class AswPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Medium = StringField(re=r'(COPPER)')
        PassiveState = StringField(re=r'(ON)')
        PortId = IntegerField(r=lambda v: 1<= v <=24)
        Speed = IntegerField(r=lambda v: v == 10 or v == 100)
        State = StringField(re=r'(ON)')

class ARSClass(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    XsdVersion = FloatField()
    ATA = IntegerField()
    Network = StringField(re=r'(A|B)')

    class AswPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        Medium = StringField(re=r'(COPPER)')
        PassiveState = StringField(re=r'(ON)')
        PortId = IntegerField(r=lambda v: 1<= v <=24)
        Speed = IntegerField(r=lambda v: v == 10 or v == 100)
        State = StringField(re=r'(ON)')

    class PwrPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        PowerType = StringField(re=r'(28 V DC)')


class ARS(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    NameDef = StringField()
    GuidDef = StringField()
    XsdVersion = FloatField()
    EquipmentPosition = IntegerField()
    MACAddress = StringField()
    Network = StringField(re=r'(A|B)')

    classDef = ForeignKeyField('ARSClass')

    class AswPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()
        CalculatedWatermark = StringField()
        PriorityQueueDepth = StringField()

        classDef = ForeignKeyField('ARSClass.AswPhysPort')

    class PwrPhysPort(Model):
        Name = StringField()
        Guid = StringField(primary_key=True)
        NameDef = StringField()
        GuidDef = StringField()

        classDef = ForeignKeyField('ARSClass.PwrPhysPort')

    class Loc_Ref(Model):
        SrcName = StringField()
        SrcGuid = StringField(primary_key=True)


class SwitchApplicationClass(Model):
    Name = StringField()
    Guid = StringField(primary_key=True)
    XsdVersion = FloatField()
    PartitionId = IntegerField()
    IDAL = StringField(re=r'A')

    class HFQueuingPort(Model):
        Name = StringField()
        Guid = StringField()
        Direction = StringField(re=r'(Destination|Source)')
        MessageSize = IntegerField()
        Networks = StringField(re=r'(A|B)')
        QueueLength = IntegerField()
        SamplePeriod = Optional( IntegerField() )
        WKSMessageSize = Optional( IntegerField() )
        WKSPort = StringField(re=r'(True|False)')
        WKSPortNumber = Optional( IntegerField() )
        RefreshPeriod = Optional( IntegerField() )

        class RP(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            DataFormatType = StringField(re=r'(COD|UINT|OPAQUE|BLK)')
            ParameterSize = IntegerField()
            SysLatencyWCLimit = IntegerField()
            BitOffsetWithinMsg = Optional( IntegerField() )

        class A664Message(Model):
            Name          = StringField()
            Guid          = StringField(primary_key=True)
            EdeEnable     = StringField(re=r'(False)')
            MessageOverhead = IntegerField()
            MessagePad    = IntegerField()
            MessageSize   = IntegerField()
            TransmissionIntervalMinimum = FloatField()
            MsgDataProtocolType = StringField(re=r'(Parametric data|ARINC 624 Unicast|Loopback Unicast|ARINC 624 Multicast|ARINC 615A|ICMP|SNMP Agent)')

            class DS(Model):
                Name          = StringField()
                Guid          = StringField(primary_key=True)
                ByteOffsetFSF = Optional( IntegerField() )
                ByteOffsetWithinMsg = IntegerField()
                DataSetSize   = IntegerField()
                DsDataProtocolType = StringField(re=r'(A664_FSS|Parametric data)')

                class DP(Model):
                    Name       = StringField()
                    Guid       = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType    = StringField(re=r'(BLK)')
                    CodedSet   = Optional( StringField() )
                    ParameterSize     = IntegerField()
                    PublishedLatency  = Optional( FloatField() )
                    TransmissionIntervalMinimum = Optional( FloatField() )

    class HFSamplingPort(Model):
        Name = StringField()
        Guid = StringField()
        Direction = StringField(re=r'(Source|Destination)')
        MessageSize = IntegerField()
        Networks = StringField(re=r'(A|B)')
        RefreshPeriod = IntegerField()
        SamplePeriod = Optional( IntegerField() )

        class A664Message(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            EdeEnable = StringField(re=r'(False)')
            MessageOverhead = IntegerField()
            MessagePad = IntegerField()
            MessageSize = IntegerField()
            TransmissionIntervalMinimum = FloatField()
            MsgDataProtocolType = StringField(re=r'(Parametric data)')

            class DS(Model):
                Name = StringField()
                Guid = StringField(primary_key=True)
                ByteOffsetFSF = Optional( IntegerField() )
                ByteOffsetWithinMsg = IntegerField()
                DataSetSize = IntegerField()
                DsDataProtocolType = StringField(re=r'(A664_FSS|Parametric data)')

                class DP(Model):
                    Name = StringField()
                    Guid = StringField(primary_key=True)
                    BitOffsetWithinDS = IntegerField()
                    DataFormatType = StringField(re=r'(A664_FSB|RESV|DIS|COD|PAD|UINT)')
                    CodedSet = Optional( StringField() )
                    ParameterSize = IntegerField()
                    PublishedLatency  = Optional( FloatField() )
                    TransmissionIntervalMinimum = Optional( FloatField() )

        class RP(Model):
            Name = StringField()
            Guid = StringField(primary_key=True)
            BitOffsetWithinMsg = Optional( IntegerField() )
            DataFormatType = Optional( StringField(re=r'(RESV|DIS|BLK|A664_FSB|SINT|PAD|UBNR|COD|ISO-5|UINT|BOOL)') )
            ParameterSize = Optional( IntegerField() )
            SysLatencyWCLimit  = Optional( IntegerField() )


class SwitchApplication(Model):
    Guid = StringField(primary_key=True)
    GuidDef = StringField()
    Hardware = StringField()
    IpAddress = StringField()
    Name = StringField()
    NameDef = StringField()
    XsdVersion = FloatField()

    classDef = ForeignKeyField('SwitchApplicationClass')
        
    class HFQueuingPort(Model):
        Guid = StringField(primary_key=True)
        GuidDef = StringField()
        Name = StringField()
        NameDef = StringField()
        PathName = Optional( StringField() )

        classDef = ForeignKeyField('SwitchApplicationClass.HFQueuingPort')
        
        class A664Message(Model):
            Guid = StringField(primary_key=True)
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()
            SubVLID = IntegerField(r=lambda v: 0 <= v <= 3)
            VLID = IntegerField()

            classDef = ForeignKeyField('SwitchApplicationClass.HFQueuingPort.A664Message')
            
            class DS(Model):
                Guid = StringField(primary_key=True)
                GuidDef = StringField()
                Name = StringField()
                NameDef = StringField()

                classDef = ForeignKeyField('SwitchApplicationClass.HFQueuingPort.A664Message.DS')
                
                class DP(Model):
                    Guid = StringField(primary_key=True)
                    GuidDef = StringField()
                    Name = StringField()
                    NameDef = StringField()

                    classDef = ForeignKeyField('SwitchApplicationClass.HFQueuingPort.A664Message.DS.DP')
                
        class Dataflow_Ref(Model):
            SrcGuid = StringField()
            SrcName = StringField()
            
        class Ep_Ref(Model):
            SrcGuid = StringField(primary_key=True)
            SrcName = StringField()
            
        class RP(Model):
            Guid = StringField(primary_key=True)
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()

            classDef = ForeignKeyField('SwitchApplicationClass.HFQueuingPort.RP')
                         
            class Pub_Ref(Model):
                SrcGuid = StringField(primary_key=True)
                SrcName = StringField()

                srcObj  = ForeignKeyField(
                    [
                        'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                        'A653ApplicationComponent.A653QueuingPort.A664Message.DS.DP',
                        'SwitchApplication.HFQueuingPort.A664Message.DS.DP',
                    ])
                        
    class HFSamplingPort(Model):
        Guid = StringField(primary_key=True)
        GuidDef = StringField()
        Name = StringField()
        NameDef = StringField()
        PathName = Optional( StringField() )

        classDef = ForeignKeyField('SwitchApplicationClass.HFSamplingPort')
                    
        class A664Message(Model):
            Guid = StringField(primary_key=True)
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()
            SubVLID = IntegerField(r=lambda v: 0 <= v <= 3)
            VLID = IntegerField()

            classDef = ForeignKeyField('SwitchApplicationClass.HFSamplingPort.A664Message')

                            
            class DS(Model):
                Guid = StringField(primary_key=True)
                GuidDef = StringField()
                Name = StringField()
                NameDef = StringField()

                classDef = ForeignKeyField('SwitchApplicationClass.HFSamplingPort.A664Message.DS')
                                    
                class DP(Model):
                    Guid = StringField(primary_key=True)
                    GuidDef = StringField()
                    Name = StringField()
                    NameDef = StringField()        

                    classDef = ForeignKeyField('SwitchApplicationClass.HFSamplingPort.A664Message.DS.DP')

            
        class Dataflow_Ref(Model):
            SrcGuid = StringField(primary_key=True)
            SrcName = StringField()
            
        class RP(Model):
            Guid = StringField(primary_key=True)
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()

            classDef = ForeignKeyField('SwitchApplicationClass.HFSamplingPort.RP')

                            
            class Pub_Ref(Model):
                SrcGuid = StringField(primary_key=True)
                SrcName = StringField()

                srcObj  = ForeignKeyField(
                [
                    'HostedFunction.HFSamplingPort.A664Message.DS.DP',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                ])


class A653ApplicationComponentClass(Model):
    ATA = StringField()
    ComputeTime = Optional( FloatField() )
    Criticality = StringField()
    FloatingPointExceptionEnable = Optional( StringField() )
    Guid = StringField(primary_key=True)
    IDAL = Optional( StringField() )
    MemoryBssSize = IntegerField()
    MemoryDataSize = IntegerField()
    MemoryPersistentBssSize = IntegerField()
    MemoryPersistentDataSize = IntegerField()
    MemoryRoDataSize = IntegerField()
    MemoryTextSize = IntegerField()
    Name = StringField()
    PartitionId = IntegerField()
    PartitionType = StringField()
    Period = IntegerField()
    RequiredMemorySize = IntegerField()
    SchedulePriority = Optional( IntegerField() )
    TotalTime = Optional( IntegerField() )
    XsdVersion = FloatField()
            
    class A653QueuingPort(Model):
        Direction = StringField()
        Guid = StringField(primary_key=True)
        MessageSize = IntegerField()
        Name = StringField()
        Networks = StringField()
        Notes = Optional( StringField() )
        QueueLength = IntegerField()
        RefreshPeriod = Optional( IntegerField() )
        SamplePeriod = Optional( IntegerField() )
        WKSMessageSize = Optional( IntegerField() )
        WKSPort = Optional( StringField() )
        WKSPortNumber = Optional( IntegerField() )
                    
        class A664Message(Model):
            EdeEnable = StringField()
            Guid = StringField(primary_key=True)
            MessageOverhead = IntegerField()
            MessagePad = IntegerField()
            MessageSize = IntegerField()
            MsgDataProtocolType = StringField()
            Name = StringField()
            TransmissionIntervalMinimum = IntegerField()
                            
            class DS(Model):
                ByteOffsetFSF = Optional( IntegerField() )
                ByteOffsetWithinMsg = IntegerField()
                DataSetSize = IntegerField()
                DsDataProtocolType = StringField()
                Guid = StringField(primary_key=True)
                Name = StringField()
                                    
                class A429Word(Model):
                    BitOffsetWithinDS = IntegerField()
                    Guid = StringField(primary_key=True)
                    Name = StringField()
                    Notes = Optional( StringField() )
                                            
                    class DP(Model):
                        BitOffsetWithinDS = IntegerField()
                        CodedSet = Optional( StringField() )
                        DataFormatType = StringField()
                        FullScaleRngMax = Optional( FloatField() )
                        FullScaleRngMin = Optional( IntegerField() )
                        FuncRngMax = Optional( FloatField() )
                        FuncRngMin = Optional( IntegerField() )
                        Guid = StringField(primary_key=True)
                        Label = Optional( IntegerField() )
                        LsbRes = Optional( FloatField() )
                        Multiplier = Optional( FloatField() )
                        Name = StringField()
                        Notes = Optional( StringField() )
                        OneState = Optional( StringField() )
                        ParameterSize = IntegerField()
                        PublishedLatency = IntegerField()
                        TransmissionIntervalMinimum = IntegerField()
                        Units = Optional( StringField() )
                        ZeroState = Optional( StringField() )
                                            
                class DP(Model):
                    BitOffsetWithinDS = IntegerField()
                    CodedSet = Optional( StringField() )
                    DataFormatType = StringField()
                    Guid = StringField(primary_key=True)
                    Name = StringField()
                    Notes = Optional( StringField() )
                    OneState = Optional( StringField() )
                    ParameterSize = IntegerField()
                    PublishedLatency = IntegerField()
                    TransmissionIntervalMinimum = IntegerField()
                    ZeroState = Optional( StringField() )             
            
        class RP(Model):
            BitOffsetWithinMsg = Optional( IntegerField() )
            DataFormatType = StringField()
            Guid = StringField(primary_key=True)
            Label = Optional( IntegerField() )
            Name = StringField()
            Notes = Optional( StringField() )
            ParameterSize = IntegerField()
            SDIExpected = Optional( IntegerField() )
            SysLatencyWCLimit = IntegerField()
        
    class A653SamplingPort(Model):
        ChangeAuthority = Optional( StringField() )
        Direction = StringField()
        Guid = StringField(primary_key=True)
        MessageSize = Optional( IntegerField() )
        Name = StringField()
        Networks = StringField()
        Notes = Optional( StringField() )
        RefreshPeriod = IntegerField()
        SamplePeriod = Optional( IntegerField() )
                    
        class A664Message(Model):
            ChangeAuthority = Optional( StringField() )
            EdeEnable = StringField()
            Guid = StringField(primary_key=True)
            MessageOverhead = IntegerField()
            MessagePad = IntegerField()
            MessageSize = IntegerField()
            MsgDataProtocolType = StringField()
            Name = StringField()
            TransmissionIntervalMinimum = IntegerField()
                            
            class DS(Model):
                ByteOffsetFSF = Optional( IntegerField() )
                ByteOffsetWithinMsg = IntegerField()
                ChangeAuthority = Optional( StringField() )
                DataSetSize = IntegerField()
                DsDataProtocolType = StringField()
                Guid = StringField(primary_key=True)
                Name = StringField()
                                    
                class A429Word(Model):
                    BitOffsetWithinDS = IntegerField()
                    Guid = StringField(primary_key=True)
                    Name = StringField()
                    Notes = Optional( StringField() )
                                            
                    class DP(Model):
                        BitOffsetWithinDS = IntegerField()
                        CodedSet = Optional( StringField() )
                        DataFormatType = StringField()
                        FullScaleRngMax = Optional( FloatField() )
                        FullScaleRngMin = Optional( FloatField() )
                        FuncRngMax = Optional( FloatField() )
                        FuncRngMin = Optional( FloatField() )
                        Guid = StringField(primary_key=True)
                        Label = Optional( IntegerField() )
                        LsbRes = Optional( FloatField() )
                        Multiplier = Optional( FloatField() )
                        Name = StringField()
                        Notes = Optional( StringField() )
                        OneState = Optional( StringField() )
                        ParameterSize = IntegerField()
                        PublishedLatency = IntegerField()
                        TransmissionIntervalMinimum = IntegerField()
                        Units = Optional( StringField() )
                        ZeroState = Optional( StringField() )
                    
                class DP(Model):
                    BitOffsetWithinDS = IntegerField()
                    ChangeAuthority = Optional( StringField() )
                    CodedSet = Optional( StringField() )
                    DataFormatType = StringField()
                    FullScaleRngMax = Optional( IntegerField() )
                    FullScaleRngMin = Optional( IntegerField() )
                    FuncRngMax = Optional( IntegerField() )
                    FuncRngMin = Optional( IntegerField() )
                    Guid = StringField(primary_key=True)
                    Name = StringField()
                    Notes = Optional( StringField() )
                    OneState = Optional( StringField() )
                    ParameterSize = IntegerField()
                    PublishedLatency = IntegerField()
                    TransmissionIntervalMinimum = IntegerField()
                    ZeroState = Optional( StringField() )          
                            
        class RP(Model):
            BitOffsetWithinMsg = Optional( IntegerField() )
            DataFormatType = StringField()
            Guid = StringField(primary_key=True)
            Label = Optional( IntegerField() )
            LsbRes = Optional( IntegerField() )
            Multiplier = Optional( IntegerField() )
            Name = StringField()
            ParameterSize = IntegerField()
            SDIExpected = Optional( IntegerField() )
            SysLatencyWCLimit = IntegerField()


class A653ApplicationComponent(Model):
    ComputeTime = Optional( FloatField() )
    Guid = StringField()
    GuidDef = StringField()
    Hardware = StringField()
    IpAddress = StringField()
    Name = StringField()
    NameDef = StringField()
    TotalTime = FloatField()
    XsdVersion = FloatField()

    classDef = ForeignKeyField('A653ApplicationComponentClass')
    
        
    class A653QueuingPort(Model):
        EdeAgeMax = Optional( IntegerField() )
        EdeAgeValidation = Optional( StringField() )
        EventEnabled = Optional( StringField() )
        Guid = StringField()
        GuidDef = StringField()
        Name = StringField()
        NameDef = StringField()
        PathName = Optional( StringField() )

        classDef = ForeignKeyField('A653ApplicationComponentClass.A653QueuingPort')

            
        class A664Message(Model):
            Guid = StringField()
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()
            SubVLID = StringField()
            VLID = Optional( IntegerField() )

            classDef = ForeignKeyField('A653ApplicationComponentClass.A653QueuingPort.A664Message')
            
            class DS(Model):
                Guid = StringField()
                GuidDef = StringField()
                Name = StringField()
                NameDef = StringField()

                classDef = ForeignKeyField('A653ApplicationComponentClass.A653QueuingPort.A664Message.DS')
                
                class A429Word(Model):
                    Guid = StringField()
                    GuidDef = StringField()
                    Name = StringField()
                    NameDef = StringField()

                    classDef = ForeignKeyField('A653ApplicationComponentClass.A653QueuingPort.A664Message.DS.A429Word')
                        
                    class DP(Model):
                        Guid = StringField()
                        GuidDef = StringField()
                        Name = StringField()
                        NameDef = StringField()   

                        classDef = ForeignKeyField('A653ApplicationComponentClass.A653QueuingPort.A664Message.DS.A429Word.DP')
                    
                class DP(Model):
                    Guid = StringField()
                    GuidDef = StringField()
                    Name = StringField()
                    NameDef = StringField()

                    classDef = ForeignKeyField('A653ApplicationComponentClass.A653QueuingPort.A664Message.DS.DP')
            
        class Dataflow_Ref(Model):
            SrcGuid = StringField()
            SrcName = StringField()
            
        class Ep_Ref(Model):
            SrcGuid = StringField()
            SrcName = StringField()
            
        class RP(Model):
            Guid = StringField()
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()

            classDef = ForeignKeyField('A653ApplicationComponentClass.A653QueuingPort.RP')
 
            class Pub_Ref(Model):
                SrcGuid = StringField()
                SrcName = StringField()

                srcObj  = ForeignKeyField(
                [
                    'HostedFunction.A429Port.A429Channel',
                    'HostedFunction.A429Port.A429Channel.A429Word',
                    'HostedFunction.A429Port.A429Channel.A429Word.DP',
                    'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                    'A653ApplicationComponent.A653QueuingPort.A664Message.DS.DP',
                    'RIUApplication.HFQueuingPort.A664Message.DS.DP',
                    'SwitchApplication.HFQueuingPort.A664Message.DS.DP',
                ])
        
    class A653SamplingPort(Model):
        EdeAgeMax = Optional( IntegerField() )
        EdeAgeValidation = Optional( StringField() )
        EventEnabled = Optional( StringField() )
        Guid = StringField()
        GuidDef = StringField()
        Name = StringField()
        NameDef = StringField()
        PathName = Optional( StringField() )

        classDef = ForeignKeyField('A653ApplicationComponentClass.A653SamplingPort')

                
        class A664Message(Model):
            Guid = StringField()
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()
            SubVLID = StringField()
            VLID = Optional( IntegerField() )

            classDef = ForeignKeyField('A653ApplicationComponentClass.A653SamplingPort.A664Message')

                            
            class DS(Model):
                Guid = StringField()
                GuidDef = StringField()
                Name = StringField()
                NameDef = StringField()

                classDef = ForeignKeyField('A653ApplicationComponentClass.A653SamplingPort.A664Message.DS')

                                    
                class A429Word(Model):
                    Guid = StringField()
                    GuidDef = StringField()
                    Name = StringField()
                    NameDef = StringField()

                    classDef = ForeignKeyField('A653ApplicationComponentClass.A653SamplingPort.A664Message.DS.A429Word')

                                            
                    class DP(Model):
                        CodedSet = Optional( StringField() )
                        Guid = StringField()
                        GuidDef = StringField()
                        Name = StringField()
                        NameDef = StringField()

                        classDef = ForeignKeyField('A653ApplicationComponentClass.A653SamplingPort.A664Message.DS.A429Word.DP')

                                            
                class DP(Model):
                    Guid = StringField()
                    GuidDef = StringField()
                    Name = StringField()
                    NameDef = StringField()

                    classDef = ForeignKeyField('A653ApplicationComponentClass.A653SamplingPort.A664Message.DS.DP')
                                               
        class Dataflow_Ref(Model):
            SrcGuid = StringField()
            SrcName = StringField()
            
        class RP(Model):
            Guid = StringField()
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()

            classDef = ForeignKeyField('A653ApplicationComponentClass.A653SamplingPort.RP')
                            
            class Emb_Ref(Model):
                SrcGuid = StringField()
                SrcName = StringField()
                
            class GP_Usage_Ref(Model):
                SrcGuid = StringField()
                SrcName = StringField()
                
            class Pub_Ref(Model):
                SrcGuid = StringField()
                SrcName = StringField()

                srcObj  = ForeignKeyField(
                [
                    'HostedFunction.AnalogPort.AnalogDiscreteParameter.DP',
                    'HostedFunction.AnalogPort.AnalogSignalParameter.DP',
                    'HostedFunction.A429Port.A429Channel.A429Word',
                    'HostedFunction.A429Port.A429Channel.A429Word.DP',
                    'HostedFunction.CANPort.CANMessage.DP',
                    'HostedFunction.CANPort.CANMessage.A429Word.DP',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.A429Word.DP',
                    'HostedFunction.HFSamplingPort.A664Message.DS.DP',
                    'HostedFunction.HFQueuingPort.A664Message.DS.DP',
                    'HostedFunction.HFQueuingPort.A664Message.DS.A429Word.DP',
                    'A653ApplicationComponent.A653SamplingPort.A664Message.DS.DP',
                    'RIUApplication.HFQueuingPort.A664Message.DS.DP',
                    'RIUApplication.HFSamplingPort.A664Message.DS.DP',
                    'SwitchApplication.HFQueuingPort.A664Message.DS.DP',
                    'SwitchApplication.HFSamplingPort.A664Message.DS.DP',
                ])


class CCR(Model):
    ATA = IntegerField()
    DCPowerBudgeted = IntegerField()
    GEResponsible = StringField()
    Guid = StringField()
    MTBFBudgeted = IntegerField()
    Name = StringField()
    ThermalCoolingMethod = StringField()
    VolumeBudgeted = FloatField()
    WeightBudgeted = FloatField()
    XsdVersion = FloatField()
            
    class ACS(Model):
        EquipmentPosition = IntegerField()
        Guid = StringField()
        GuidDef = StringField()
        MACAddress = StringField()
        Name = StringField()
        NameDef = StringField()

        classDef = ForeignKeyField('ACSClass')
            
        class AswPhysPort(Model):
            CalculatedWatermark = StringField()
            Guid = StringField()
            GuidDef = StringField()
            Name = StringField()
            NameDef = StringField()
            PriorityQueueDepth = StringField()

            classDef = ForeignKeyField('ACSClass.AswPhysPort')
        
    class GPM(Model):
        EdeSubscriberIndex = IntegerField()
        EquipmentPosition = IntegerField()
        Guid = StringField()
        GuidDef = StringField()
        HwTableBankIndex = IntegerField()
        Name = StringField()
        NameDef = StringField()

        classDef = ForeignKeyField('GPMClass')
            
        class AesPhysPort(Model):
            Guid = StringField()
            GuidDef = StringField()
            MACAddress = StringField()
            MDIOPreamble = StringField()
            Name = StringField()
            NameDef = StringField()

            classDef = ForeignKeyField('GPMClass.AesPhysPort')
            
        class GPMSchedule(Model):
            MajorTimeFrame = IntegerField()
            Name = StringField()
            ScheduleID = IntegerField()
                
            class ScheduleWindow(Model):
                Name = StringField()
                WindowDuration = FloatField()          
        
    class LB(Model):
        Guid = StringField()
        Name = StringField()
        PhysProtocolType = StringField()
                    
        class Port_Ref(Model):
            Guid = StringField()
            Name = StringField()


class GPMClass(Model):
    ATA = IntegerField()
    ESChannelType = StringField()
    ESHighIntegrity = StringField()
    ESMemory = IntegerField()
    ESTechLatencyRx = FloatField()
    ESTechLatencyTx = FloatField()
    ESTransmitPolicy = StringField()
    ESVendor = StringField()
    ESVersion = StringField()
    Guid = StringField()
    Integrity = StringField()
    MaxDrift = IntegerField()
    Name = StringField()
    TS_RxLagError = IntegerField()
    TS_RxLeadError = IntegerField()
    TS_TxLagError = IntegerField()
    TS_TxLeadError = IntegerField()
    XsdVersion = FloatField()
        
    class AesPhysPort(Model):
        Guid = StringField()
        Medium = StringField()
        Name = StringField()
        Network = StringField()
        Speed = IntegerField()
        State = StringField()