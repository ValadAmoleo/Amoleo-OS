/* Finding and opening a game's box art, for the builds that show it. */
#ifndef SLOT_BOX_OPEN_H
#define SLOT_BOX_OPEN_H
#include "slot_box.h"
#include "slot_box_view.h"
/* The box file for the current game, named like its cartridge art. */
static void Slot_BoxPath(char *path,unsigned size)
{
    char stem[100];
    Slot_Stem(slot_index[slot_platform],stem,sizeof(stem));
    snprintf(path,size,SLOT_DIR "/BOXES/%s/%s.box",slot_platform_names[Slot_MenuPlatform()],stem);
}
static unsigned Slot_HasBox(void)
{
    char path[256];
    Slot_BoxPath(path,sizeof(path));
    if(f_open(&gfile,path,FA_READ)!=FR_OK) return 0;
    f_close(&gfile);
    return 1;
}
/* Loads into the frame buffer's memory (the menu redraws itself afterwards). */
static void Slot_ViewBox(void)
{
    char path[256],stem[100];
    unsigned char *data=(unsigned char*)pReadCache;
    SlotBox box;UINT got=0;unsigned size,good=0;
    Slot_BoxPath(path,sizeof(path));
    Slot_Stem(slot_index[slot_platform],stem,sizeof(stem));
    if(f_open(&gfile,path,FA_READ)==FR_OK) {
        size=f_size(&gfile);
        if(size<=BOX_FILE_LIMIT && f_read(&gfile,data,size,&got)==FR_OK && got==size)
            good=Box_Parse(&box,data,size);
        f_close(&gfile);
    }
    if(!good){Slot_Message("Box art could not be read","B: return");wait_btn();return;}
    Box_View(&box,stem);
    Slot_InvalidateFast();
}
#endif
