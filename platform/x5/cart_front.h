/* The X5's share of the front end. No in-game hooks, so no hotkey rows. */
#ifndef SLOT_CART_FRONT_H
#define SLOT_CART_FRONT_H
#include "../../common/slot_settings_rows.h"
#include "../everdrive-pro/launch.h"
#include "../../common/slot_clock_menu.h"
static void Cart_BootNotes(void){}
static void Cart_AboutExtra(void){}
static const char *const slot_setting_labels[]={"Appearance","Skeuomorphic","Animation","Wrap carousel",
    "UI sounds","Remember shelf","Start shelf","Show clock","Font","Show titles",
    "Set date and time","Exit to EverDrive menu","Help","About"};
static const unsigned char slot_setting_rows[]={SET_APPEARANCE,SET_SKEUO,SET_ANIMATION,SET_WRAP,
    SET_SOUNDS,SET_REMEMBER,SET_START,SET_CLOCK,SET_FONT,SET_TITLES,SET_DATE,SET_EXIT,SET_HELP,SET_ABOUT};
static void Cart_SettingsOpen(unsigned row,unsigned down)
{
    if(!(down&KEY_A))return;
    if(row==SET_DATE)Slot_ClockMenu();
    else if(row==SET_EXIT)SlotEd_NativeMenu();
}
#endif
