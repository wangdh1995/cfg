#include "mainwindow.h"
#include <QApplication>

int main(int argc, char *argv[])
{
    QApplication a(argc, argv);
    MainWindow w;
    w.show();
    QApplication::setOrganizationName("CONNECT");
    QApplication::setApplicationName("TTFC-Odyssey");
    return a.exec();
}
