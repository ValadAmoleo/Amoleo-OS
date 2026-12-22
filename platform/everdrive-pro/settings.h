#ifndef SLOT_ED_SETTINGS_H
#define SLOT_ED_SETTINGS_H
static void Slot_ShowAbout(void);
static const char *const slot_setting_labels[]={"Appearance","Skeuomorphic","Animation","Wrap carousel",
    "UI sounds","Remember shelf","Start shelf","Show clock","Font","Show titles","In-game hotkeys","EverDrive menu","Help","About"};
static void SlotEd_Help(void)
{
    static const char *const lines[]={
        "Left/Right: game  L/R: letter",
        "Select+L/R: system  Up/Down: folder",
        "A: play   Start: settings",
        "Select: favourite  B: game options",
        0,0};
    char hold[40],menu[40];unsigned first=slot_menu_keys&-slot_menu_keys;
    snprintf(hold,sizeof(hold),"Hold %s 3s: return",Slot_KeyName(slot_return_key));
    if(!gl_reset_on)strcpy(hold,"Hold to return: Off");
    snprintf(menu,sizeof(menu),"Menu: %s+%s",Slot_KeyName(first),Slot_KeyName(slot_menu_keys^first));
    unsigned i,armed=0;
    unsigned page=0,dirty=1,total=sizeof(slot_setting_labels)/sizeof(*slot_setting_labels);
    unsigned pages=1+Slot_HelpSettings(slot_setting_labels,total,0,0);
    while(1){
        if(dirty){
            if(!page){
            Slot_Background();Slot_Centred("Help",15,Slot_Ink());
            {const char *text[7];
             for(i=0;i<7;i++)text[i]=i==5?hold:i==6?menu:lines[i];
             Slot_TextColumn(text,7,34,13,Slot_Ink());}
            }else Slot_HelpSettings(slot_setting_labels,total,page-1,1);
            Slot_Present();dirty=0;
        }
        VBlankIntrWait();UIAudio_Update();scanKeys();
        {
            unsigned down=keysDown();
            if(Slot_DialogCanClose(&armed,keysHeld(),down))return;
            if(armed && (down&(KEY_LEFT|KEY_RIGHT))){page=(page+(down&KEY_LEFT?pages-1:1))%pages;dirty=1;}
        }
    }
}
static void SlotEd_HotkeysMenu(void)
{
    static const char *const labels[]={"Hold to return","Return button","Menu button 1","Menu button 2"};
    unsigned selected=0,dirty=1,armed=0;
    while(1){
        unsigned first=slot_menu_keys&-slot_menu_keys,keys[]={slot_return_key,first,slot_menu_keys^first};
        unsigned down,repeat;
        if(dirty){
            const char *values[]={gl_reset_on?"On":"Off",Slot_KeyName(keys[0]),Slot_KeyName(keys[1]),Slot_KeyName(keys[2])};
            Slot_SettingsPage("In-game hotkeys",labels,values,4,selected);Slot_Present();dirty=0;
        }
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
static void SlotEd_SettingsMenu(void)
{
    const char *const *labels=slot_setting_labels;
    enum { total=sizeof(slot_setting_labels)/sizeof(*slot_setting_labels) };
    unsigned selected=0,dirty=1,armed=0,original_style=slot_skeuo;
    while(1){
        unsigned down,repeat;
        if(dirty){
            const char *values[]={Slot_ThemeName(),
                slot_skeuo?"On":"Off",slot_animations?"On":"Off",slot_wrap?"On":"Off",
                launcher_sounds_enabled?"On":"Off",slot_remember?"On":"Off",Slot_StartName(),
                slot_clock_visible?"On":"Off",slot_chunky_font?"Chunky":"Thin",slot_show_titles?"On":"Off",">",">","",""};
            Slot_Settings(labels,values,total,selected);Slot_HelpRow(labels[selected]);
            slot_redraw_top=0;slot_redraw_bottom=160;Slot_Present();dirty=0;
        }else if(Slot_HelpMoved(labels[selected])){
            Slot_HelpRow(labels[selected]);slot_redraw_top=SLOT_HELP_Y;slot_redraw_bottom=SLOT_HELP_Y+12;
            Slot_Present();slot_redraw_top=0;slot_redraw_bottom=160;
        }
        VBlankIntrWait();UIAudio_Update();scanKeys();
        if(!armed){armed=!keysHeld();continue;}
        down=keysDown();repeat=keysDownRepeat()|down;
        if(down&KEY_B){
            if(!Slot_SaveConfig()){Slot_Message("Settings write failed","Check card space");wait_btn();}
            if(original_style!=slot_skeuo){Slot_BlankShelf();Slot_Present();Slot_ResetCache();Slot_WarmCache();}
            Slot_ClearNav();return;
        }
        if(repeat&KEY_UP){selected=(selected+total-1)%total;dirty=1;}
        if(repeat&KEY_DOWN){selected=(selected+1)%total;dirty=1;}
        if(down&(KEY_A|KEY_LEFT|KEY_RIGHT)){
            switch(selected){
                case 0:Slot_CycleTheme(down&KEY_LEFT?-1:1);break;
                case 1:slot_skeuo^=1;break;
                case 2:slot_animations^=1;break;
                case 3:slot_wrap^=1;break;
                case 4:launcher_sounds_enabled^=1;break;
                case 5:slot_remember^=1;break;
                case 6:Slot_ToggleStart();break;
                case 7:slot_clock_visible^=1;break;
                case 8:slot_chunky_font^=1;break;
                case 9:slot_show_titles^=1;break;
                case 10:if(down&KEY_A)SlotEd_HotkeysMenu();break;
                case 11:if(down&KEY_A)SlotEd_NativeMenu();break;
                case 12:if(down&KEY_A)SlotEd_Help();break;
                case 13:if(down&KEY_A)Slot_ShowAbout();break;
            }
            if(selected<10){slot_config_dirty=1;Slot_SaveConfig();}
            dirty=1;
        }
    }
}
#endif
