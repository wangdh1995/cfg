#include "configuredlg.h"
#include "ui_configuredlg.h"
#include <QSettings>
#include <QDir>
#include <QFileDialog>
#include <qDebug>
#include <QtCore>

ExcuteProcress::ExcuteProcress(QMap<QString,QMap<QString,QString>> cfg_cmd_map)
{
    cfg_cmd_map_ = cfg_cmd_map;
    qRegisterMetaType<QProcess::ExitStatus>("QProcess::ExitStatus");
}

bool sortVecByOrder(ProcressInfo& process1,ProcressInfo& process2)
{
   return (process1.order < process2.order);
}

void ExcuteProcress::run()
{
    QMap<QString,QMap<QString,QString>>::iterator iter = cfg_cmd_map_.begin();
    int index = 0;
    for(iter; iter != cfg_cmd_map_.end(); ++iter) {
        QMap<QString,QString>::iterator iter_value = iter.value().begin();

        QString program = "";
        QStringList arguments;
        int order = 0;
        for(iter_value; iter_value != iter.value().end(); ++iter_value) {
            QString cfg_name = iter_value.key();

            QString cfg_path = iter_value.value();
            if(cfg_name == "EXE_PATH") {
                program = cfg_path;
            }
            else if(cfg_name == "EXECUTE_ORDER") {
                order = cfg_path.toInt();
            }
            else {
                arguments <<  QString("--%1=%2").arg(cfg_name).arg(cfg_path);
            }


        }

        my_process_ = new QProcess(this);
        connect(my_process_, SIGNAL(started()),this, SLOT(ExeStarted()));
        connect(my_process_, SIGNAL(finished(int, QProcess::ExitStatus)),this,SLOT(ExeFinished(int,QProcess::ExitStatus)));
        connect(my_process_, SIGNAL(readyReadStandardOutput()), this, SLOT(ProcessOutput()));
        connect(my_process_, SIGNAL(readyReadStandardError()), this, SLOT(ProcessOutput()));

        QFileInfo  program_file(program);
        if(program_file.isFile()) {
            my_process_->start(program, arguments);
            qDebug()<< program << arguments;
            while(my_process_ != Q_NULLPTR) {
                QThread::msleep(500);
                QCoreApplication::processEvents();
            }

        } else {
             emit(Output("not exsit: " + program));
        }
        emit(ProcessScale(++index,cfg_cmd_map_.size()));
    }
}

void ExcuteProcress::ExeStarted()
{
    QString arg;
    foreach (QString var, my_process_->arguments()) {
        arg.append(var);
    }
    emit(Output("start: " + my_process_->program()+ " " + arg));
}

void ExcuteProcress::ExeFinished(int exitCode, QProcess::ExitStatus status)
{
    emit(Output("finsh: " + my_process_->program()));
    my_process_ = Q_NULLPTR;
}

void ExcuteProcress::ProcessOutput()
{
    QString info_error = my_process_->readAllStandardError();
    if(!info_error.isEmpty()) {
        emit(Output(info_error));
    }

    QString info_out = my_process_->readAllStandardOutput();
    if(!info_out.isEmpty()) {
        emit(Output(info_out));
    }
}


ConfigureDlg::ConfigureDlg(QWidget *parent) :
    QWidget(parent),
    ui(new Ui::ConfigureDlg)
{
    ui->setupUi(this);
    QSettings setting;
    const QString cfg_path = setting.value(SETTINGKEY, QDir::currentPath()).toString();
    QFileInfo py_file(cfg_path,CFGIFILENAME);
    ui->lineEdit_cfg_path->setText(py_file.filePath());
    SetUpCfgValueHeader();
    SetUpCfgValueUi();

}

ConfigureDlg::~ConfigureDlg()
{
    delete ui;
}

void ConfigureDlg::SetUpCfgValueUi()
{
    ui->table_cfg_value->setSortingEnabled (false);//can't sort when setupUi
    cfg_cmd_map_.clear();
    for(int i = 0; i < ui->table_cfg_value->rowCount(); ++i) {
        for(int j = 0; j < ui->table_cfg_value->columnCount(); ++j) {
            QTableWidgetItem* item = ui->table_cfg_value->item(i,j);
            delete item;
        }
    }
    ui->table_cfg_value->clearContents();
    int row = 0;

    QSettings settings(ui->lineEdit_cfg_path->text(), QSettings::IniFormat);
    settings.setIniCodec(QTextCodec::codecForName("UTF-8"));
    QStringList groups = settings.childGroups();
    foreach(QString group,groups) {
        settings.beginGroup(group);
        QStringList keys = settings.childKeys();
        QMap<QString,QString> key_vale;
        foreach(QString key,keys) {
            key_vale.insert(key,settings.value(key).toString());
            row++;
        }
        cfg_cmd_map_.insert(group,key_vale);
        settings.endGroup();
    }

    ui->table_cfg_value->setRowCount(row);
    ui->table_cfg_value->setColumnCount(2);

    QMap<QString,QMap<QString,QString>>::iterator iter = cfg_cmd_map_.begin();
    for(iter; iter != cfg_cmd_map_.end(); ++iter) {
        QString cfg_type = iter.key();
        QMap<QString,QString>::iterator iter_value = iter.value().begin();
        for(iter_value; iter_value != iter.value().end(); ++iter_value) {
            QString cfg_name = iter_value.key();
            QString cfg_path = iter_value.value();
            --row;
            QTableWidgetItem* cfg_name_item = new QTableWidgetItem(cfg_type+":"+cfg_name);
            cfg_name_item->setFlags(cfg_name_item->flags() & (~Qt::ItemIsEditable));
            ui->table_cfg_value->setItem(row,0,cfg_name_item);
            ui->table_cfg_value->setItem(row,1,new QTableWidgetItem(cfg_path));
        }
    }

    ui->progressBar->setMinimum(0);
    ui->progressBar->setMaximum(cfg_cmd_map_.size());
    ui->progressBar->setValue(0);
    ui->table_cfg_value->setSortingEnabled (true);
}

void ConfigureDlg::SetUpCfgValueHeader()
{
    ui->table_cfg_value->setColumnCount(2);
    ui->table_cfg_value->verticalHeader()->setVisible(false);
    ui->table_cfg_value->setSelectionBehavior(QAbstractItemView::SelectRows);
    ui->table_cfg_value->horizontalHeader()->setSectionResizeMode(QHeaderView::Stretch);

    QStringList header;
    header<<"Name"<<"Value";
    ui->table_cfg_value->setHorizontalHeaderLabels(header);
}

void ConfigureDlg::ReadUiCfgValue()
{
    cfg_cmd_map_.clear();
    for(int i = 0; i < ui->table_cfg_value->rowCount(); ++i) {

        QString key;
        QString value;
        for(int j = 0; j < ui->table_cfg_value->columnCount(); ++j) {
            if( ui->table_cfg_value->item(i,j) != NULL){
                if(0 == j) {
                    key = ui->table_cfg_value->item(i,j)->text();
                }
                else if(1 == j) {
                    value = ui->table_cfg_value->item(i,j)->text();
                }
                else;
            }
        }

        QStringList name_list = key.split(SPLITSTR);
        QString group = name_list[0];

        if(cfg_cmd_map_.contains(group)) {
            cfg_cmd_map_[group].insert(name_list[1],value);
        } else {
            QMap<QString,QString> key_vale;
            key_vale.insert(name_list[1],value);
            cfg_cmd_map_.insert(group,key_vale);
        }
    }


    QSettings settings(ui->lineEdit_cfg_path->text(), QSettings::IniFormat);
    settings.setIniCodec(QTextCodec::codecForName("UTF-8"));

    QMap<QString,QMap<QString,QString>>::iterator iter = cfg_cmd_map_.begin();
    for(iter; iter != cfg_cmd_map_.end(); ++iter) {
        QString group = iter.key();
        settings.beginGroup(group);
        QMap<QString,QString>::iterator iter_value = iter.value().begin();
        for(iter_value; iter_value != iter.value().end(); ++iter_value) {
            QString cfg_name = iter_value.key();
            QString cfg_path = iter_value.value();
            settings.setValue(cfg_name, cfg_path);
        }
        settings.endGroup();
    }
}

void ConfigureDlg::on_btn_cfg_path_clicked()
{
    QSettings setting;
    const QString last_opened_file = setting.value(SETTINGKEY, QDir::currentPath()).toString();
    const QString file_path = QFileDialog::getOpenFileName(this, tr("Open File"), last_opened_file,
                                                        tr("(*.ini)"));
    if(!file_path.isEmpty()) {
        ui->lineEdit_cfg_path->setText(file_path);
        setting.setValue(SETTINGKEY,file_path);

        SetUpCfgValueUi();
    }
}

void ConfigureDlg::on_btn_generate_clicked()
{
    ui->btn_generate->setEnabled(false);
    ui->progressBar->setValue(0);
    ui->textEdit_builer_tips->clear();

    ReadUiCfgValue();
    ExcuteProcress* excute_thread = new ExcuteProcress(cfg_cmd_map_);
    connect(excute_thread,SIGNAL(Output(QString)),this,SLOT(ProcessOutput(QString)));
    connect(excute_thread,SIGNAL(ProcessScale(int,int)),this,SLOT(ProcessScale(int,int)));
    thread_pool_.start(excute_thread);
}

void ConfigureDlg::ProcessOutput(QString info)
{
    ui->textEdit_builer_tips->append(info);
}

void ConfigureDlg::ProcessScale(int index, int count)
{
    ui->progressBar->setValue(index);
    if(index == count){
        ui->btn_generate->setEnabled(true);
    }
}


