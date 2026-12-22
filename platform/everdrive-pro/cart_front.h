/* The GBA Pro's share of the front end: launching, its Settings rows and the
   in-game hotkeys. */
#ifndef SLOT_CART_FRONT_H
#define SLOT_CART_FRONT_H
#include "../../common/slot_settings_rows.h"
#include "launch.h"
static void Cart_BootNotes(void){}
static void Cart_AboutExtra(void)
{
#ifdef SLOT_ED_TEST_BUILD
    Slot_Centred(slot_ed_running_firmware_test==SLOT_ED_TEST_BUILD_ID?
        "IRQ test 5: firmware OK":"IRQ test 5: FW mismatch",128,slot_theme==2?0x1084:0x7fff);
#endif
}
static const char *const slot_setting_labels[]={"Appearance","Skeuomorphic","Animation","Wrap carousel",
    "UI sounds","Remember shelf","Start shelf","Show clock","Font","Show titles","In-game hotkeys","EverDrive menu","Help","About"};
static const unsigned char slot_setting_rows[]={SET_APPEARANCE,SET_SKEUO,SET_ANIMATION,SET_WRAP,
    SET_SOUNDS,SET_REMEMBER,SET_START,SET_CLOCK,SET_FONT,SET_TITLES,SET_HOTKEYS,SET_EXIT,SET_HELP,SET_ABOUT};
static void SlotEd_HotkeysMenu(void)
{
    static const char *const labels[]={"Hold to return","Return button","Menu button 1","Menu button 2"};
    unsigned selected=0,dirty=1,armed=0;
    while(1){
        unsigned first=slot_menu_keys&-slot_menu_keys,keys[]={slot_return_key,first,slot_menu_keys^first};
        unsigned down,repeat;
        if(dirty){
            const char *values[]={gl_reset_on?"On":"Off",Slot_KeyName(keys[0]),Slot_KeyName(keys[1]),Slot_KeyName(keys[2])};
            Slot_SettingsPage("In-game hotkeys",labels,values,4,selected);Slot_PresentHelp(labels[selected]);dirty=0;
        }else Slot_TickHelp(labels[selected]);
        VBlankIntrWait();UIAudio_Update();scanKeys();
        if(!armed){armed=!keysHeld();continue;}
        down=keysDown();repeat=keysDownRepeat()|down;
        if(down&KEY_B)return;
        if(repeat&KEY_UP){selected=(selected+3)%4;dirty=1;}
        if(repeat&KEY_DOWN){selected=(selected+1)%4;dirty=1;}
        if(down&(KEY_A|KEY_LEFT|KEY_RIGHT)){
            if(!selected)gl_reset_on^=1;
            else{
                unsigned key=keys[selected-1],other=selected>1?keys[4-selected]:0;
                do{
                    if(down&KEY_LEFT)key=key==1?512:key>>1;
                    else key=key==512?1:key<<1;
                }while(other && !Slot_MenuKeysValid(key|other));
                keys[selected-1]=key;slot_return_key=keys[0];slot_menu_keys=keys[1]|keys[2];
            }
            slot_config_dirty=1;Slot_SaveConfig();dirty=1;
        }
    }
}
static void Cart_SettingsOpen(unsigned row,unsigned down)
{
    if(!(down&KEY_A))return;
    if(row==SET_HOTKEYS)SlotEd_HotkeysMenu();
    else if(row==SET_EXIT)SlotEd_NativeMenu();
}
#endif
