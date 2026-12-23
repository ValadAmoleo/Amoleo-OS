/* slot. advance on the EverDrive GBA Mini / X5: the Pro front end over FatFs,
   started by a stub in the stock menu that also loads the chosen game. */
#include <gba.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include "ff.h"
#include "handover.h"
#include "slot_hotkeys.h"
#include "../everdrive-pro/boot_diag.h"

/* The shared Pro front end, with SLOT_X5 where the two differ. */
#define SLOT_EVERDRIVE_PRO 1
#include "cart.h"
#define MAX_files 512
#define MAX_path_len 256
#define MAX_pReadCache_size 0x20000
#define LAUNCHER_FILE_LIST_PSRAM_ADDRESS 0x087A0000u
#define LAUNCHER_VIEW_LIST 0
#define SD_list 0
#define VideoBuffer ((u16*)0x06000000)
typedef struct {char filename[100];unsigned filesize;} FM_FILE_FS;
#define pFilename_buffer ((FM_FILE_FS*)LAUNCHER_FILE_LIST_PSRAM_ADDRESS)
static FM_FILE_FS pFilename_temp;
static unsigned char pReadCache[MAX_pReadCache_size] EWRAM_BSS __attribute__((aligned(4)));
static signed char g_ui_audio_buffer[8192] EWRAM_BSS __attribute__((aligned(4)));
static char currentpath[256];
static unsigned folder_total,game_total_SD,recents_view_active,launcher_active_page;
static unsigned gl_show_Thumbnail,launcher_carousel_animations,launcher_sounds_enabled=1,slot_loading_dark;
static unsigned gl_reset_on=1,gl_rts_on,gl_sleep_on,gl_boot_mode_pref;
static FIL gfile;
static DIR dir;
static FILINFO fileinfo;
static FATFS slot_volume EWRAM_BSS;
static void delay(unsigned ticks){while(ticks--)__asm__ volatile("nop");}
#include "slot_audio_driver.h"
static void UIAudio_PlayBack(void){}

/* The Pro writes cartridge memory through its MCU; here it is ordinary memory,
   written a halfword at a time. */
#define ADDR_FCI_RAM1 0x04000000u
static void ed_fci_wr(u32 address,void *data,u32 length)
{
    volatile u16 *to=(volatile u16*)(0x08000000u+(address-ADDR_FCI_RAM1));
    const unsigned char *from=data;
    u32 i;
    for(i=0;i+1<length;i+=2) *to++=(u16)(from[i]|from[i+1]<<8);
    if(length&1) *to=from[i];
}

static void SetPSRampage(unsigned page){(void)page;}
static void Launcher_StoreFileRecord(unsigned index,const char *name,unsigned size)
{
    FM_FILE_FS *records=(FM_FILE_FS*)pReadCache;
    memset(&pFilename_temp,0,sizeof(pFilename_temp));
    size_t length=strlen(name);
    if(length>=sizeof(pFilename_temp.filename))return;
    memcpy(pFilename_temp.filename,name,length+1);
    pFilename_temp.filesize=size;
    memcpy(&records[index],&pFilename_temp,sizeof(pFilename_temp));
}
static int Slot_CompareRecords(const void *left,const void *right)
{
    return strcasecmp(((const FM_FILE_FS*)left)->filename,((const FM_FILE_FS*)right)->filename);
}
static void Sort_file(unsigned count)
{
    FM_FILE_FS *records=(FM_FILE_FS*)pReadCache;
    qsort(records,count,sizeof(*records),Slot_CompareRecords);
    if(count)dmaCopy(records,pFilename_buffer,count*sizeof(*records));
}
#define UNBCD(x) (((x)&15)+(((x)>>4)*10))
/* The cartridge clock: the usual GPIO one, once the EverDrive switches it on. */
void ed_rtc_on(void);void ed_rtc_off(void);
void rtc_gpio_enable(void);void rtc_gpio_disenable(void);
int rtc_get(u8 *data);int rtc_gettime(u8 *data);void rtc_set(u8 *data);
static void rtc_enable(void){ed_rtc_on();rtc_gpio_enable();}
static void rtc_disenable(void){rtc_gpio_disenable();ed_rtc_off();}

static void wait_btn(void)
{
    unsigned armed=0;
    do{VBlankIntrWait();UIAudio_Update();scanKeys();if(!keysHeld())armed=1;}
    while(!armed || !(keysDown()&(KEY_A|KEY_B)));
}
static void Launcher_BeginLaunchScreen(void){}
static void Launcher_EndLaunchIndicator(void){}
static void Slot_SetAddonOptions(unsigned theme,unsigned hold,unsigned menu)
{(void)theme;(void)hold;(void)menu;}
static unsigned SD_list_MENU(unsigned index,unsigned select,unsigned recent);
/* GB and GBC games go through the stock menu's own emulators. */
static unsigned SlotEd_EmulatorReady(unsigned platform){(void)platform;return 1;}
#include "slot_frontend.h"

extern void SlotX5_Return(unsigned action) __attribute__((noreturn,long_call));
unsigned char diskCloseRW(void);
extern unsigned slot_sd_error;
static void SlotX5_Leave(unsigned action)
{
    f_unmount("");diskCloseRW();
    Slot_FadeBlack();UIAudio_Stop();
    SlotX5_Return(action);
}
static void SlotEd_NativeMenu(void)
{
    Slot_CancelArt();Slot_ClearNav();
    if(!Slot_SaveConfig()){Slot_Message("Settings write failed","Check card space");wait_btn();return;}
    SlotX5_Leave(X5_BROWSER);
}
static unsigned SD_list_MENU(unsigned index,unsigned select,unsigned recent)
{
    char path[256];
    (void)index;(void)select;(void)recent;
    memset(path,0,sizeof(path));
    snprintf(path,sizeof(path),"%s",slot_boot_path);
    ed_fci_wr(ADDR_FCI_RAM1+(X5_MAILBOX-0x08000000u),path,sizeof(path));
    SlotX5_Leave(X5_LAUNCH);
}

int main(void)
{
    SlotEd_BlackScreen();
    irqInit();irqSet(IRQ_VBLANK,Slot_VBlank);irqEnable(IRQ_VBLANK);
    UIAudio_Init();
    FRESULT mounted=f_mount(&slot_volume,"",1);
    if(mounted!=FR_OK){
        char message[48];
        snprintf(message,sizeof(message),"SD card not read %u/%02X/%04X. B: stock",
            (unsigned)mounted,slot_sd_error,*(volatile u16*)0x080000d0u);
        SlotEd_DiagStage(1,message,0);
        do{VBlankIntrWait();scanKeys();}while(!(keysDown()&KEY_B));
        SlotX5_Return(X5_BROWSER);
    }
    f_mkdir("/GBASYS/SLOT");
    REG_BLDCNT=0xff;REG_BLDY=16;Slot_BootSplash();
    Slot_Run();
}
