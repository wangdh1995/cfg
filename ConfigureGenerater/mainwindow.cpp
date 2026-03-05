#include "mainwindow.h"
#include "ui_mainwindow.h"
#include "configuredlg.h"
#include <QVBoxLayout>

MainWindow::MainWindow(QWidget *parent) :
    QMainWindow(parent),
    ui(new Ui::MainWindow)
{
    ui->setupUi(this);

    configure_dlg_ = new ConfigureDlg();
    ui->verticalLayout_2->addWidget(configure_dlg_);
}

MainWindow::~MainWindow()
{
    delete ui;
}
