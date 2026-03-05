#ifndef CONFIGUREDLG_H
#define CONFIGUREDLG_H

#include <QWidget>
#include <QProcess>
#include <QMap>
#include <QRunnable>
#include <QThreadPool>
namespace Ui {
class ConfigureDlg;
}


#define SPLITSTR ":"
#define CFGIFILENAME "config.ini"
#define SETTINGKEY   "cfgfilepath"

class ConfigureDlg : public QWidget
{
    Q_OBJECT

public:
    friend class ExcuteProcress;
    explicit ConfigureDlg(QWidget *parent = 0);
    ~ConfigureDlg();

    void SetUpCfgValueUi();
    void SetUpCfgValueHeader();

    void ReadUiCfgValue();

private slots:
    void on_btn_cfg_path_clicked();

    void on_btn_generate_clicked();
    void ProcessOutput(QString info);
    void ProcessScale(int index, int count);

private:
    Ui::ConfigureDlg *ui;
    QMap<QString,QMap<QString,QString>> cfg_cmd_map_;
    QThreadPool thread_pool_;
};

struct ProcressInfo
{
    int order;
    QString  program ;
    QStringList  arguments;
};

class ExcuteProcress : public QObject, public QRunnable
{
    Q_OBJECT
signals:
    void Output(QString info);
    void ProcessScale(int index,int count);

public:
    ExcuteProcress(QMap<QString,QMap<QString,QString>> cfg_cmd_map);

    void run();


private slots:
    void ExeStarted();
    void ExeFinished(int exitCode, QProcess::ExitStatus status);
    void ProcessOutput();

private:
    QProcess* my_process_;
    QMap<QString,QMap<QString,QString>> cfg_cmd_map_;
};

#endif // CONFIGUREDLG_H
