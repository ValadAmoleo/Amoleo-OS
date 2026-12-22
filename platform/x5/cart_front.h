/* The X5's share of the front end. No in-game hooks, so no hotkey rows; the
   clock is set in the EverDrive menu. */
#ifndef SLOT_CART_FRONT_H
#define SLOT_CART_FRONT_H
#include "../../common/slot_settings_rows.h"
#include "../everdrive-pro/launch.h"
static void Cart_BootNotes(void){}
static void Cart_AboutExtra(void){}
static const char *const slot_setting_labels[]={"Appearance","Skeuomorphic","Animation","Wrap carousel",
    "UI sounds","Remember shelf","Start shelf","Show clock","Font","Show titles","Exit to EverDrive menu","Help","About"};
static const unsigned char slot_setting_rows[]={SET_APPEARANCE,SET_SKEUO,SET_ANIMATION,SET_WRAP,
    SET_SOUNDS,SET_REMEMBER,SET_START,SET_CLOCK,SET_FONT,SET_TITLES,SET_EXIT,SET_HELP,SET_ABOUT};
static void Cart_SettingsOpen(unsigned row,unsigned down)
{if(row==SET_EXIT && down&KEY_A)SlotEd_NativeMenu();}
#endif
