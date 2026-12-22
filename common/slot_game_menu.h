/* Included after each frontend's shelf renderer and path adapter.
   The adapter provides Slot_OptionsPath (for slot_menu_version) and
   Slot_MenuPlatform. B opens: Version (when there is another copy), then for
   GBA games the features and save type of that copy, and on the Omega DE
   "Put in NOR". */
enum { SLOT_ROW_VERSION, SLOT_ROW_FEATURES, SLOT_ROW_SAVE, SLOT_ROW_NOR, SLOT_ROW_BOX };
static void Slot_CartBack(void)
{
    static const char *const features[]={"Default","On","Off"};
#ifdef SLOT_EVERDRIVE_PRO
    static const char *const saves[]={"Auto","EEPROM","SRAM","Flash 64K","Flash 128K","None"};
#else
    static const char *const saves[]={"Auto","SRAM","EEPROM 8K","EEPROM 512","Flash 64K","Flash 128K"};
#endif
    SlotGameOptions game,next;char path[256],position[16];unsigned selected=0,dirty=1,armed=0,save_type=0;
    unsigned char rows[5];unsigned count=0,gba,versions,boxed=0;
    if(!slot_count)return;
    gba=Slot_MenuPlatform()==0;
    slot_menu_version=0;
    Slot_CancelArt();
    Slot_ListVersions(slot_index[slot_platform]);
    versions=slot_version_count>1;
#ifndef SLOT_EVERDRIVE_PRO
    boxed=Slot_HasBox(); /* no scans, no row */
#endif
    if(!gba && !versions && !boxed)return;
    if(versions)rows[count++]=SLOT_ROW_VERSION;
    if(gba){
        rows[count++]=SLOT_ROW_FEATURES;rows[count++]=SLOT_ROW_SAVE;
#ifndef SLOT_EVERDRIVE_PRO
        rows[count++]=SLOT_ROW_NOR;
#endif
    }
    if(boxed)rows[count++]=SLOT_ROW_BOX;
    memset(&game,0,sizeof(game));
    if(gba){
        if(!Slot_OptionsPath(path) || !Slot_GameLoad(path,&game)){
            Slot_Message("Game options unavailable","Check the SD card");wait_btn();return;
        }
        save_type=Slot_GameSaveType(&game);
    }
    while(1){
        unsigned down,row=rows[selected],i;
        if(dirty){
            const char *labels[5],*values[5];
            for(i=0;i<count;i++){
                if(rows[i]==SLOT_ROW_VERSION){
                    snprintf(position,sizeof(position),"%u of %u",slot_menu_version+1,slot_version_count);
                    labels[i]="Version  A: play";values[i]=position;
                }else if(rows[i]==SLOT_ROW_FEATURES){labels[i]="In-game features";values[i]=features[game.features];}
                else if(rows[i]==SLOT_ROW_SAVE){labels[i]="Save type";values[i]=saves[save_type];}
                else if(rows[i]==SLOT_ROW_BOX){labels[i]="View box art";values[i]="A";}
                else {labels[i]="Put in NOR (Mode B)";values[i]="A";}
            }
            Slot_DrawShelf(slot_index[slot_platform],0,0,0);
            Slot_GameOptionsPanel(selected,labels,values,count,versions?slot_version_names[slot_menu_version]:0);
            slot_redraw_top=0;slot_redraw_bottom=160;
            Slot_Present();dirty=0;
        }
        VBlankIntrWait();UIAudio_Update();scanKeys();down=keysDown();
        if(!armed){if(!keysHeld())armed=1;continue;}
        if(down&KEY_B){UIAudio_PlayBack();return;}
        if(down&(KEY_UP|KEY_DOWN)){
            selected=(selected+(down&KEY_UP?count-1:1))%count;dirty=1;UIAudio_PlaySfx(UI_SFX_MOVE);
        }else if(down&(KEY_A|KEY_LEFT|KEY_RIGHT)){
            if(row==SLOT_ROW_VERSION){
                if(down&KEY_A){slot_launch_version=slot_menu_version;Slot_Play();return;}
                slot_menu_version=(slot_menu_version+(down&KEY_LEFT?slot_version_count-1:1))%slot_version_count;
                if(gba){
                    if(!Slot_OptionsPath(path) || !Slot_GameLoad(path,&game)){
                        Slot_Message("Game options unavailable","Check the SD card");wait_btn();return;
                    }
                    save_type=Slot_GameSaveType(&game);
                }
                dirty=1;UIAudio_PlaySfx(UI_SFX_MOVE);
            }else if(row==SLOT_ROW_BOX){
#ifndef SLOT_EVERDRIVE_PRO
                if(down&KEY_A){
                    Slot_ViewBox();
                    /* draw the menu before leaving the viewer's screen mode */
                    Slot_DrawShelf(slot_index[slot_platform],0,0,0);
                    slot_redraw_top=0;slot_redraw_bottom=160;
                    Slot_Present();Box_Leave();armed=0;dirty=1;
                }
#endif
            }else if(row==SLOT_ROW_NOR){
#ifndef SLOT_EVERDRIVE_PRO
                if(down&KEY_A){
                    if(!Slot_GamePrepareSave(&game)){
                        Slot_Message("Game options unavailable","Check the SD card");wait_btn();return;
                    }
                    Slot_SendToNor(slot_menu_version);return;
                }
#endif
            }else{
                unsigned save=row==SLOT_ROW_SAVE,value=save?save_type:game.features,limit=save?6:3;
                value=(value+(down&KEY_LEFT?limit-1:1))%limit;next=game;
                if(!save)next.features=value;
#ifdef SLOT_EVERDRIVE_PRO
                else {next.save_choice=value;next.save_stamp=SLOT_GAME_PENDING;}
                if(!Slot_GameSave(&next)){
#else
                if(save?!Slot_GameSetSaveType(&game,value):!Slot_GameSave(&next)){
#endif
                    Slot_Message("Options could not be saved","Check card space");wait_btn();
                }else{game=next;if(save)save_type=value;UIAudio_PlaySfx(UI_SFX_MOVE);}
                dirty=1;
            }
        }
    }
}
