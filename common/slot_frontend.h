/* slot. advance: cartridge shelves on the DS Style backend. GPL-3.0-or-later. */
#ifndef SLOT_FRONTEND_H
#define SLOT_FRONTEND_H
#include "slot_render.h"
#include "slot_format.h"
#include "slot_fast_cache.h"
#include "slot_timing.h"
#include "slot_transition.h"
#ifdef SLOT_EVERDRIVE_PRO
#include "return.h"
#else
#include "slot_return_io.h"
#endif
#include "slot_clock.h"
#include "slot_game_options_io.h"
#define SLOT_DIR "/SYSTEM/SLOT"
#ifdef SLOT_EVERDRIVE_PRO
#define SLOT_CONFIG "/SLOTADV/SETTINGS.TXT"
#define SLOT_CONFIG_TMP "/SLOTADV/SETTINGS.TMP"
#define SLOT_CONFIG_BAK "/SLOTADV/SETTINGS.BAK"
#else
#define SLOT_CONFIG SLOT_DIR "/SETTINGS.TXT"
#define SLOT_CONFIG_TMP SLOT_DIR "/SETTINGS.TMP"
#define SLOT_CONFIG_BAK SLOT_DIR "/SETTINGS.BAK"
#endif
/* Page-zero PSRAM: 5 x 24 KiB images, ending before DS Style's 64 KiB file table. */
#ifdef SLOT_EVERDRIVE_PRO
#define SLOT_CACHE_BASE 0x08770000
#else
#define SLOT_CACHE_BASE 0x08FD0000
#endif
#define SLOT_CACHE_STRIDE 0x6000
#define SLOT_STAGE (pReadCache+240*160*2)
#define SLOT_CACHE_PIXELS 12288
#define SLOT_CACHE_SLOTS 5
_Static_assert(SLOT_CACHE_BASE+SLOT_CACHE_STRIDE*SLOT_CACHE_SLOTS <= LAUNCHER_FILE_LIST_PSRAM_ADDRESS,"PSRAM overlap");
_Static_assert(240*160*2+SLOT_CACHE_STRIDE<=MAX_pReadCache_size,"EWRAM scratch overflow");
_Static_assert(104*112<=SLOT_CACHE_PIXELS,"Cartridge too big");
typedef struct { int index; unsigned valid, missing; } SlotCache;
static SlotCache slot_cache[SLOT_CACHE_SLOTS];
/* Scrolling streams at most 24 BMP rows between frames. The job owns its FIL
   and buffer, so drawing never overwrites a half-loaded image. */
#define SLOT_ART_ROWS 24
static FIL slot_art_file EWRAM_BSS;
static uint16_t slot_art_pixels[120*SLOT_ART_ROWS] EWRAM_BSS __attribute__((aligned(4)));
static unsigned slot_art_active,slot_art_bank,slot_art_row,slot_art_changed;
static void Slot_CancelArt(void)
{if(slot_art_active){f_close(&slot_art_file);slot_art_active=0;}}
static unsigned slot_index[4],slot_counts[4];
static unsigned slot_animations=1,slot_wrap=1,slot_remember=1,slot_addon=1;
static unsigned slot_return_key=SLOT_DEFAULT_RETURN_KEY,slot_menu_keys=SLOT_DEFAULT_MENU_KEYS;
static unsigned slot_last_platform=0,slot_last_shelf,slot_config_dirty=0,slot_warning=0;
static unsigned slot_skipped=0,slot_scan_error=0;
static char slot_library[3][MAX_path_len] EWRAM_BSS;
static char slot_title[100] EWRAM_BSS;
#ifndef SLOT_EVERDRIVE_PRO
static unsigned slot_show_titles;
#endif
#ifndef SLOT_EVERDRIVE_PRO
/* A shelf is a folder of Games/<system> that holds games. ROMs left directly in
   Games/<system> are the unnamed first shelf. Inside a shelf folder, a sub-folder
   is one game: <Game>/<Game>.<ext>, and <Game>/<Version>/<rom> for other versions. */
#define SLOT_SHELVES 16
#define SLOT_SHELF_NAME 64
#define SLOT_VERSIONS 16
#define SLOT_FOLDER_ENTRY 0xFFFFFFFFu
static char slot_shelf_names[SLOT_SHELVES][SLOT_SHELF_NAME] EWRAM_BSS;
static unsigned slot_shelf_total,slot_shelf[3];
static unsigned short slot_shelf_index[3][SLOT_SHELVES] EWRAM_BSS;
static char slot_folder[MAX_path_len] EWRAM_BSS;
static char slot_version_names[SLOT_VERSIONS][SLOT_SHELF_NAME] EWRAM_BSS;
static char slot_version_files[SLOT_VERSIONS][100] EWRAM_BSS;
static unsigned slot_version_count,slot_launch_version;
static DIR slot_subdir EWRAM_BSS;
static FILINFO slot_subinfo EWRAM_BSS;
#endif
static char slot_path[300] EWRAM_BSS;
static char slot_line[512] EWRAM_BSS;
static unsigned slot_scan_missing=0;
static unsigned slot_count;
#include "slot_busy.h"
#ifndef SLOT_EVERDRIVE_PRO
#define SLOT_FAVOURITE_BASE 0x08900000 /* PSRAM; rebuilt after every launch */
#include "slot_favourites.h"
#endif
static const char *slot_toast;
static unsigned slot_start,slot_start_folder;
static unsigned slot_toast_start;

#include "slot_theme_io.h"

static void Slot_ReadUsername(void)
{
    unsigned char data[64];UINT got;FRESULT result;
    slot_username[0]=0;
    if(f_open(&gfile,"/USERNAME.TXT",FA_READ)!=FR_OK)return;
    result=f_read(&gfile,data,sizeof(data),&got);f_close(&gfile);
    if(result==FR_OK)Slot_ParseUsername(data,got,slot_username);
}

static void Slot_Present(void)
{
    VBlankIntrWait();
    dmaCopy(slot_frame+slot_redraw_top*240,VideoBuffer+slot_redraw_top*240,(slot_redraw_bottom-slot_redraw_top)*240*2);
}
/* The shelf, with a short notice over the top of it. */
static void Slot_PresentShelf(void)
{
    const char *text=slot_toast;
    if(text && slot_redraw_top<23){
        int width=(int)Slot_TextWidth(text)+20;
        Slot_Rect((240-width)/2,5,width,18,Slot_CustomActive()?Slot_PanelGround():slot_theme==2?SLOT_RGB(232,228,220):SLOT_RGB(40,33,34));
        Slot_Centred(text,8,Slot_CustomActive()?Slot_PanelInk():Slot_Ink());
    }
    Slot_Present();
}
static void Slot_Toast(const char *message){slot_toast=message;slot_toast_start=slot_vblanks;}
static void Slot_ResetCache(void)
{
    Slot_CancelArt();slot_art_changed=0;
    Slot_InvalidateFast();
    unsigned i; for(i=0;i<SLOT_CACHE_SLOTS;i++) { slot_cache[i].valid=0; slot_cache[i].index=-1; }
}
static int Slot_Normalize(int index)
{
    return Slot_IndexForCount(index,slot_count,slot_wrap);
}
static void Slot_Stem(unsigned index,char *out,unsigned size)
{
    char *dot;
    snprintf(out,size,"%s",Slot_GameFilename(index));
    dot=strrchr(out,'.'); if(dot) *dot=0;
}
#include "slot_star.h"
#include "slot_busy_screen.h"
static void Slot_ReadTitle(void)
{
    slot_title[0]=0;
    if(slot_count) {
        char name[sizeof(slot_title)];
        Slot_Stem(slot_index[slot_platform],name,sizeof(name));
        Slot_PlainName(name,slot_title,sizeof(slot_title),0,0);
        if(!slot_title[0])snprintf(slot_title,sizeof(slot_title),"%s",name);
    }
}
static unsigned Slot_LoadBMP(const char *path,uint16_t *destination,unsigned platform)
{
    unsigned char header[54]; UINT got; unsigned w,h,y; FRESULT result;
    result=f_open(&gfile,path,FA_READ);
    if(result!=FR_OK) return 0;
    result=f_read(&gfile,header,sizeof(header),&got);
    if(result!=FR_OK || got!=sizeof(header) ||
       !Slot_BMPValid(header,f_size(&gfile),slot_widths[platform],slot_heights[platform])) {
        f_close(&gfile); return 0;
    }
    w=Slot_Le32(header+18); h=Slot_Le32(header+22);
    /* The read stage aliases only drawing bank zero. Preserve the other
       neighbours instead of reloading every sprite whenever the shelf moves. */
    slot_fast_source[0]=0;Slot_InvalidateFastSource(destination);
    result=f_read(&gfile,SLOT_STAGE,w*h*2,&got);
    if(result!=FR_OK || got!=w*h*2){f_close(&gfile);return 0;}
    f_close(&gfile);
    Slot_DecodeBMP555((uint16_t*)SLOT_STAGE,w*h);
    for(y=0;y<h;y++) {
        uint16_t *row=(uint16_t*)SLOT_STAGE+y*w;
        dmaCopy(row,destination+(h-1-y)*w,w*2);
    }
    return 1;
}
static SlotCache *Slot_GetCache(int index)
{
    unsigned i; index=Slot_Normalize(index);
    if(index<0) return 0;
    for(i=0;i<SLOT_CACHE_SLOTS;i++) if(slot_cache[i].valid && slot_cache[i].index==index) return &slot_cache[i];
    return 0;
}
static const uint16_t *Slot_CachedPixels(SlotCache *cache)
{
    unsigned i=(unsigned)(cache-slot_cache);
    return (const uint16_t*)(SLOT_CACHE_BASE+i*SLOT_CACHE_STRIDE);
}
static void Slot_LoadFallback(uint16_t *pixels,const char *name,unsigned platform)
{
#ifdef SLOT_EVERDRIVE_PRO
    uint16_t *output=pixels;
    Slot_InvalidateFast();pixels=(uint16_t*)SLOT_STAGE;
#endif
    unsigned w=slot_widths[platform],h=slot_heights[platform],row,col,n;
    unsigned panel_x=platform==0?16:15,panel_y=platform==0?17:platform==1?32:37;
    unsigned panel_w=platform==0?88:74,panel_h=platform==0?45:66;
    char plain[100];
    Slot_PlainName(name,plain,sizeof(plain),0,0);
    if(plain[0])name=plain; /* tags show as icons */
    unsigned cells=(panel_w-8)/6,len=(unsigned)strlen(name),lines=(len+cells-1)/cells;
    if(lines>(panel_h-4)/12)lines=(panel_h-4)/12;
    Slot_InvalidateFastSource(pixels);dmaCopy(Slot_Fallback(platform),pixels,w*h*2);
    for(n=0;n<lines;n++) {
        unsigned count=len-n*cells;if(count>cells)count=cells;
        unsigned x=panel_x+(panel_w-count*6)/2,y=panel_y+(panel_h-lines*12)/2+n*12,i;
        for(i=0;i<count;i++) {
            unsigned c=(unsigned char)name[n*cells+i];if(c<32 || c>126)c='?';
            for(row=0;row<12;row++)for(col=0;col<6;col++)
                if(slot_font[c][row]&(128>>col))pixels[(y+row)*w+x+i*6+col]=SLOT_RGB(40,40,47);
        }
    }
#ifdef SLOT_EVERDRIVE_PRO
    dmaCopy(pixels,output,w*h*2);
#endif
}
static void Slot_FillCacheAround(int centre)
{
    int wanted[5],d; unsigned i,j;
    /* Keep neighbours during a move. All SD reads finish before drawing starts. */
    for(d=-2;d<=2;d++) wanted[d+2]=Slot_Normalize(centre+d);
    for(i=0;i<SLOT_CACHE_SLOTS;i++) {
        unsigned keep=0;
        for(j=0;j<5;j++) if(slot_cache[i].index==wanted[j]) keep=1;
        if(!keep) slot_cache[i].valid=0;
    }
    for(j=0;j<5;j++) {
        int index=wanted[j];unsigned platform;
        if(index<0 || Slot_GetCache(index)) continue;
        for(i=0;i<SLOT_CACHE_SLOTS;i++) if(!slot_cache[i].valid) break;
        if(i==SLOT_CACHE_SLOTS) break;
        platform=Slot_GamePlatform(index);Slot_Stem(index,slot_line,sizeof(slot_line));
        snprintf(slot_path,sizeof(slot_path),SLOT_DIR "/%s/%s/%s.bmp",slot_skeuo?"CARTS":"CARTS_FLAT",slot_platform_names[platform],slot_line);
        slot_cache[i].missing=!Slot_LoadBMP(slot_path,(uint16_t*)(SLOT_CACHE_BASE+i*SLOT_CACHE_STRIDE),platform);
        if(slot_cache[i].missing)Slot_LoadFallback((uint16_t*)(SLOT_CACHE_BASE+i*SLOT_CACHE_STRIDE),slot_line,platform);
        Slot_Badges((uint16_t*)(SLOT_CACHE_BASE+i*SLOT_CACHE_STRIDE),index);Slot_BusyTick();
        slot_cache[i].index=index; slot_cache[i].valid=1;
    }
}
static void Slot_FillCache(void){Slot_FillCacheAround((int)slot_index[slot_platform]);}
static void Slot_FinishArt(unsigned missing)
{
    SlotCache *cache=&slot_cache[slot_art_bank];
    Slot_CancelArt();
    if(missing){Slot_Stem(cache->index,slot_line,sizeof(slot_line));Slot_LoadFallback((uint16_t*)Slot_CachedPixels(cache),slot_line,Slot_GamePlatform(cache->index));}
    Slot_Badges((uint16_t*)Slot_CachedPixels(cache),cache->index);
    Slot_InvalidateFastSource(Slot_CachedPixels(cache));
    cache->valid=1;cache->missing=missing;slot_art_changed=1;
}
static void Slot_RequestArtAround(int centre)
{
    static const int order[5]={0,1,-1,2,-2};
    int wanted[5];unsigned i,j,bank;
    for(j=0;j<5;j++)wanted[j]=Slot_Normalize(centre+order[j]);
    if(slot_art_active) {
        for(j=0;j<5;j++)if(slot_cache[slot_art_bank].index==wanted[j])return;
        Slot_CancelArt(); /* Fast manual taps can leave a pending cart behind. */
    }
    for(j=0;j<5;j++)if(wanted[j]>=0 && !Slot_GetCache(wanted[j])) {
        unsigned char header[54];UINT got;unsigned platform=Slot_GamePlatform(wanted[j]);
        for(bank=0;bank<SLOT_CACHE_SLOTS;bank++) {
            unsigned keep=0;
            for(i=0;i<5;i++)if(slot_cache[bank].valid && slot_cache[bank].index==wanted[i])keep=1;
            if(!keep)break;
        }
        if(bank==SLOT_CACHE_SLOTS)return;
        slot_art_bank=bank;slot_art_row=0;slot_cache[bank].valid=0;slot_cache[bank].index=wanted[j];
        Slot_InvalidateFastSource(Slot_CachedPixels(&slot_cache[bank]));
        Slot_Stem(wanted[j],slot_line,sizeof(slot_line));
        snprintf(slot_path,sizeof(slot_path),SLOT_DIR "/%s/%s/%s.bmp",slot_skeuo?"CARTS":"CARTS_FLAT",slot_platform_names[platform],slot_line);
        if(f_open(&slot_art_file,slot_path,FA_READ)!=FR_OK){Slot_FinishArt(1);return;}
        slot_art_active=1;
        if(f_read(&slot_art_file,header,sizeof(header),&got)!=FR_OK || got!=sizeof(header) ||
           !Slot_BMPValid(header,f_size(&slot_art_file),slot_widths[platform],slot_heights[platform]))Slot_FinishArt(1);
        return;
    }
}
static void Slot_PumpArt(void)
{
    unsigned w,h,rows,y,platform;UINT got;
    if(!slot_art_active)return;
    platform=Slot_GamePlatform(slot_cache[slot_art_bank].index);
    w=slot_widths[platform];h=slot_heights[platform];rows=h-slot_art_row;
    if(rows>SLOT_ART_ROWS)rows=SLOT_ART_ROWS;
    if(f_read(&slot_art_file,slot_art_pixels,w*rows*2,&got)!=FR_OK || got!=w*rows*2){Slot_FinishArt(1);return;}
    Slot_DecodeBMP555(slot_art_pixels,w*rows);
    for(y=0;y<rows;y++)dmaCopy(slot_art_pixels+y*w,(uint16_t*)Slot_CachedPixels(&slot_cache[slot_art_bank])+(h-1-slot_art_row-y)*w,w*2);
    slot_art_row+=rows;
    if(slot_art_row==h)Slot_FinishArt(0);
}
/* Show titles: a name wider than the screen pauses, scrolls to its end, pauses
   again and starts over. 1 px every 2 frames, 60-frame pauses. */
#define SLOT_TITLE_WIDTH 228
#define SLOT_TITLE_PAUSE 60
static unsigned slot_title_start,slot_title_offset;
static unsigned Slot_TitleShown(void)
{return slot_show_titles && slot_count && !slot_scan_error && !slot_warning && !slot_skipped;}
static unsigned Slot_TitleOverflow(void)
{
    unsigned width=strlen(slot_title)*(slot_chunky_font?8:6);
    return width>SLOT_TITLE_WIDTH?width-SLOT_TITLE_WIDTH:0;
}
static unsigned Slot_TitleScroll(void)
{
    unsigned over=Slot_TitleOverflow(),at;
    if(!over)return 0;
    at=(slot_vblanks-slot_title_start)%(over*2+SLOT_TITLE_PAUSE*2);
    if(at<SLOT_TITLE_PAUSE)return 0;
    at=(at-SLOT_TITLE_PAUSE)/2;
    return at>over?over:at;
}
static void Slot_DrawTitle(void)
{
    int x,plate;
    slot_title_offset=Slot_TitleScroll();
    slot_plate=1;plate=Slot_PlateShown();
    Slot_BackgroundRange(plate?127:128,141);
    slot_scrolling_text=1;
    x=Slot_TitleOverflow()?6-(int)slot_title_offset:(240-(int)Slot_TextWidth(slot_title))/2;
    if(plate)Slot_EdgedText(slot_title,x,128);
    else Slot_Text(slot_title,x,128,Slot_Ink());
    slot_scrolling_text=0;slot_plate=0;
}
static void Slot_DrawShelf(int centre_index,int progress,int drop,unsigned ticks)
{
    const uint16_t *sources[5]={0};
    unsigned platforms[5]={0};
    int d;
    slot_plate=1;
    for(d=-2;d<=2;d++) {
        if((d==0 || (slot_count>1 && !drop)) && Slot_Normalize(centre_index+d)>=0) {
            SlotCache *cache=Slot_GetCache(centre_index+d);
            platforms[d+2]=Slot_GamePlatform(Slot_Normalize(centre_index+d));
            sources[d+2]=cache?Slot_CachedPixels(cache):Slot_Fallback(platforms[d+2]);
        }
    }
    Slot_DrawShelfCarts(sources,platforms,progress,drop);
    if(!slot_partial_motion || drop)Slot_Chrome(slot_count,slot_index[slot_platform],drop?0:slot_title,ticks,
                slot_scan_error?"SD read error: restart to retry":slot_warning?(slot_platform==SLOT_FAVOURITES?"More favourites on the card":"512 game limit: more files exist"):
                slot_skipped?"Skipped long names: see guide":0);

    if(!drop && Slot_TitleShown()){
        int top=slot_redraw_top,bottom=slot_redraw_bottom;
        Slot_DrawTitle();
        slot_redraw_top=top<128?top:128;slot_redraw_bottom=bottom>141?bottom:141;
    }
    slot_plate=0;
}
static void Slot_ConfigSet(const char *name,unsigned value)
{
    if(!strcmp(name,"Skeuomorphic") && value<2)slot_skeuo=value;
    else if(!strcmp(name,"Theme") && value<4) slot_theme=value;
    else if(Slot_ConsoleSet(name,value)){}
    else if(!strcmp(name,"Animations") && value<2) slot_animations=value;
    else if(!strcmp(name,"Wrap") && value<2) slot_wrap=value;
    else if(!strcmp(name,"Sounds") && value<2) launcher_sounds_enabled=value;
    else if(!strcmp(name,"Remember") && value<2) slot_remember=value;
    else if(!strcmp(name,"Addons") && value<2) slot_addon=value;
    else if(!strcmp(name,"Reset") && value<2) gl_reset_on=value;
    else if(!strcmp(name,"States") && value<2) gl_rts_on=value;
    else if(!strcmp(name,"Sleep") && value<2) gl_sleep_on=value;
    else if(!strcmp(name,"Platform") && value<3) slot_last_platform=value;
    else if(!strcmp(name,"GBA") && value<MAX_files) slot_index[0]=value;
    else if(!strcmp(name,"GB") && value<MAX_files) slot_index[1]=value;
    else if(!strcmp(name,"GBC") && value<MAX_files) slot_index[2]=value;
    else if(!strcmp(name,"Clock") && value<2) slot_clock_visible=value;
    else if(!strcmp(name,"Start") && value<=SLOT_SHELF_COUNT) slot_start=value;
    else if(!strcmp(name,"StartFolder")) slot_start_folder=value;
    else if(!strcmp(name,"Shelf") && value<SLOT_SHELF_COUNT) slot_last_shelf=value;
    else if(!strcmp(name,"Favourite")) slot_index[SLOT_FAVOURITES]=value;
    else if(!strcmp(name,"Font") && value<2)slot_chunky_font=value;
    else if(!strcmp(name,"Titles") && value<2)slot_show_titles=value;
    else if(!strcmp(name,"ReturnKey"))slot_return_key=value;
    else if(!strcmp(name,"MenuKeys"))slot_menu_keys=value;
    else if(!strcmp(name,"Titles") && value<2)slot_show_titles=value;
    else if(!strcmp(name,"Font") && value<2)slot_chunky_font=value;
    else if(!strcmp(name,"GBAShelf") && value<SLOT_SHELVES)slot_shelf[0]=value;
    else if(!strcmp(name,"GBShelf") && value<SLOT_SHELVES)slot_shelf[1]=value;
    else if(!strcmp(name,"GBCShelf") && value<SLOT_SHELVES)slot_shelf[2]=value;
}
static const char *const slot_config_keys[]={"Theme","Animations","Wrap","Sounds","Remember","Addons","Reset","States","Sleep","Platform","GBA","GB","GBC","Skeuomorphic","Clock","ReturnKey","MenuKeys","Font","Titles","GBAShelf","GBShelf","GBCShelf","Shelf","Favourite","Start","StartFolder",
    "TimeTheme","GbaModel","DsModel","GbPlayer","Tints"};
enum { SLOT_CONFIG_KEY_COUNT=sizeof(slot_config_keys)/sizeof(*slot_config_keys),
       SLOT_CONFIG_RETURN_KEY=15,SLOT_CONFIG_MENU_KEYS=16,SLOT_CONFIG_REQUIRED_MASK=(1u<<14)-1 };
static int Slot_ConfigKey(const char *name)
{
    unsigned i; for(i=0;i<SLOT_CONFIG_KEY_COUNT;i++) if(!strcmp(name,slot_config_keys[i])) return (int)i;
    return -1;
}
static unsigned Slot_ReadConfigFile(const char *path)
{
    unsigned seen=0,ended=0,valid=1,value,pending[SLOT_CONFIG_KEY_COUNT],i,legacy,version;
    if(f_open(&gfile,path,FA_READ)!=FR_OK) return 0;
    if(!f_gets(slot_line,sizeof(slot_line),&gfile)) { f_close(&gfile); return 0; }
    slot_line[strcspn(slot_line,"\r\n")]=0;
    legacy=!strcmp(slot_line,"SlotOmega=1");
    version=legacy?1:!strcmp(slot_line,"SlotOmega=2")?2:!strcmp(slot_line,"SlotOmega=3")?3:0;
    if(!version) { f_close(&gfile); return 0; }
    /* Validate a complete snapshot before changing live settings. A truncated
       primary file cannot poison values restored from the previous snapshot. */
    while(f_gets(slot_line,sizeof(slot_line),&gfile)) {
        char *equals=strchr(slot_line,'='); int k;
        if(!equals || slot_line[0]=='#' || slot_line[0]==';') continue;
        *equals++=0; k=Slot_ConfigKey(slot_line);
        if(k>=0) {
            unsigned limit=Slot_ConsoleLimit(slot_line)?Slot_ConsoleLimit(slot_line):!strcmp(slot_line,"Start")?SLOT_SHELF_COUNT+1:!strcmp(slot_line,"StartFolder")?0x40000000u:!strcmp(slot_line,"Shelf")?SLOT_SHELF_COUNT:!strcmp(slot_line,"Favourite")?SLOT_FAVOURITE_CAPACITY:k==0?4:k==9?3:k>=10 && k<=12?MAX_files:k>=19?SLOT_SHELVES:2;
            if(!Slot_ParseNatural(equals,&value) ||
               (k==SLOT_CONFIG_RETURN_KEY?!Slot_SingleKey(value):
                k==SLOT_CONFIG_MENU_KEYS?!Slot_MenuKeysValid(value):value>=limit)) { valid=0; break; }
            seen|=1u<<k;pending[k]=value;
        } else if(!strcmp(slot_line,"End")) {
            if(!Slot_ParseNatural(equals,&value) || value!=1) valid=0;
            ended=1;
        }
    }
    /* Clock and hotkeys are optional in existing settings snapshots. */
    if(f_error(&gfile) || !ended || (seen&SLOT_CONFIG_REQUIRED_MASK)!=(version<3?8191:16383)) valid=0;
    if(f_close(&gfile)!=FR_OK) valid=0;
    if(valid) {
        slot_start=0;slot_start_folder=0;Slot_ConsoleDefaults();
        slot_clock_visible=1;slot_chunky_font=0;slot_show_titles=0;
        slot_return_key=SLOT_DEFAULT_RETURN_KEY;slot_menu_keys=SLOT_DEFAULT_MENU_KEYS;
        for(i=0;i<SLOT_CONFIG_KEY_COUNT;i++)if(seen&(1u<<i))Slot_ConfigSet(slot_config_keys[i],pending[i]);
        if(version<3){slot_skeuo=1;slot_config_dirty=1;}
        if(legacy){slot_addon=1;gl_reset_on=1;slot_config_dirty=1;}
    }
    return valid;
}
static void Slot_ReadConfig(void)
{
    if(!Slot_ReadConfigFile(SLOT_CONFIG)) Slot_ReadConfigFile(SLOT_CONFIG_BAK);
    slot_platform=slot_remember?slot_last_platform:0;
    if(slot_remember && slot_last_shelf==SLOT_FAVOURITES) slot_platform=SLOT_FAVOURITES;
    if(!slot_remember) memset(slot_index,0,sizeof(slot_index));
    if(!slot_remember && !slot_return_pending) memset(slot_shelf,0,sizeof(slot_shelf));
}
static unsigned Slot_SaveConfig(void)
{
    unsigned length; UINT written; FRESULT result;char console[80];
    if(!slot_config_dirty) return 1;
    f_mkdir("/SYSTEM"); f_mkdir(SLOT_DIR);
    length=snprintf(slot_line,sizeof(slot_line),
        "SlotOmega=3\nTheme=%u\nAnimations=%u\nWrap=%u\nSounds=%u\nRemember=%u\nAddons=%u\nReset=%u\nStates=%u\nSleep=%u\nPlatform=%u\nGBA=%u\nGB=%u\nGBC=%u\nSkeuomorphic=%u\nClock=%u\nReturnKey=%u\nMenuKeys=%u\nFont=%u\nTitles=%u\nGBAShelf=%u\nGBShelf=%u\nGBCShelf=%u\nShelf=%u\nFavourite=%u\nStart=%u\nStartFolder=%u\n%sEnd=1\n",
        slot_theme,slot_animations,slot_wrap,launcher_sounds_enabled,slot_remember,slot_addon,
        gl_reset_on,gl_rts_on,gl_sleep_on,slot_platform==SLOT_FAVOURITES?slot_last_platform:slot_platform,slot_index[0],slot_index[1],slot_index[2],slot_skeuo,slot_clock_visible,
        slot_return_key,slot_menu_keys,slot_chunky_font,slot_show_titles,slot_shelf[0],slot_shelf[1],slot_shelf[2],
        slot_platform,slot_index[SLOT_FAVOURITES],slot_start,slot_start_folder,Slot_ConsoleConfig(console,sizeof(console)));
    if(length>=sizeof(slot_line) || f_open(&gfile,SLOT_CONFIG_TMP,FA_CREATE_ALWAYS|FA_WRITE)!=FR_OK) return 0;
    result=f_write(&gfile,slot_line,length,&written);
    if(f_close(&gfile)!=FR_OK || result!=FR_OK || written!=length) return 0;
    f_unlink(SLOT_CONFIG_BAK);
    result=f_rename(SLOT_CONFIG,SLOT_CONFIG_BAK);
    if(result!=FR_OK && result!=FR_NO_FILE) return 0;
    if(f_rename(SLOT_CONFIG_TMP,SLOT_CONFIG)!=FR_OK) { f_rename(SLOT_CONFIG_BAK,SLOT_CONFIG); return 0; }
    slot_config_dirty=0; return 1;
}
static void Slot_Message(const char *title,const char *line)
{
    Slot_Background(); Slot_Centred(title,62,Slot_Ink()); Slot_Centred(line,82,Slot_Ink()); Slot_Present();
}
static void Slot_SelectDirectory(void)
{
    const char *patterns[3]={"/Games/%s","/ROMS/%s","/%s"}; unsigned n;
    for(n=0;n<3;n++) {
        snprintf(slot_library[slot_platform],MAX_path_len,patterns[n],slot_platform_names[slot_platform]);
        if(f_opendir(&dir,slot_library[slot_platform])==FR_OK) { f_closedir(&dir); return; }
    }
    snprintf(slot_library[slot_platform],MAX_path_len,"/Games/%s",slot_platform_names[slot_platform]);
}
#ifndef SLOT_EVERDRIVE_PRO
static const char *Slot_Extension(void)
{return slot_platform==0?".gba":slot_platform==1?".gb":".gbc";}
static unsigned Slot_IsRom(const char *name)
{
    const char *ext=strrchr(name,'.');if(!ext || name[0]=='.')return 0;
    return slot_platform==0?!strcasecmp(ext,".gba") || !strcasecmp(ext,".agb"):!strcasecmp(ext,Slot_Extension());
}
static unsigned Slot_Hidden(const FILINFO *info)
{return (info->fattrib&(AM_HID|AM_SYS)) || info->fname[0]=='.';}
static unsigned Slot_HasGames(const char *path)
{
    unsigned found=0;
    if(f_opendir(&slot_subdir,path)!=FR_OK)return 0;
    while(!found && f_readdir(&slot_subdir,&slot_subinfo)==FR_OK && slot_subinfo.fname[0])
        if(!Slot_Hidden(&slot_subinfo) && ((slot_subinfo.fattrib&AM_DIR) || Slot_IsRom(slot_subinfo.fname)))found=1;
    f_closedir(&slot_subdir);return found;
}
static FRESULT Slot_ListShelves(void)
{
    FRESULT result;unsigned loose=0,i;
    slot_shelf_total=0;Slot_SelectDirectory();
    result=f_opendir(&dir,slot_library[slot_platform]);
    if(result!=FR_OK)return result;
    while((result=f_readdir(&dir,&fileinfo))==FR_OK && fileinfo.fname[0]) {
        Slot_BusyTick();
        if(Slot_Hidden(&fileinfo))continue;
        if(!(fileinfo.fattrib&AM_DIR)){if(Slot_IsRom(fileinfo.fname))loose=1;continue;}
        if(strlen(fileinfo.fname)>=SLOT_SHELF_NAME || slot_shelf_total>=SLOT_SHELVES-1)continue;
        snprintf(slot_path,sizeof(slot_path),"%s/%s",slot_library[slot_platform],fileinfo.fname);
        if(!Slot_HasGames(slot_path))continue;
        for(i=slot_shelf_total;i && strcasecmp(slot_shelf_names[i-1],fileinfo.fname)>0;i--)
            memcpy(slot_shelf_names[i],slot_shelf_names[i-1],SLOT_SHELF_NAME);
        snprintf(slot_shelf_names[i],SLOT_SHELF_NAME,"%s",fileinfo.fname);slot_shelf_total++;
    }
    f_closedir(&dir);
    if(loose) {
        memmove(slot_shelf_names[1],slot_shelf_names[0],slot_shelf_total*SLOT_SHELF_NAME);
        slot_shelf_names[0][0]=0;slot_shelf_total++;
    }
    return result;
}
/* Version 0 is the game itself. */
/* The folder holding this cart's versions; 0 if the cart is a plain file. */
static unsigned Slot_GameFolder(unsigned index,char *out)
{
    char stem[100];
    Slot_Stem(index,stem,sizeof(stem));
    if(slot_platform==SLOT_FAVOURITES) {
        char *slash,*name;
        snprintf(out,MAX_path_len,"%s",Slot_FavouriteAt(index)->path);
        slash=strrchr(out,'/');if(!slash)return 0;
        *slash=0;name=strrchr(out,'/');
        return name && !strcasecmp(name+1,stem);
    }
    if(pFilename_buffer[index].filesize!=SLOT_FOLDER_ENTRY)return 0;
    return snprintf(out,MAX_path_len,"%s/%s",slot_folder,stem)<MAX_path_len;
}
static void Slot_ListVersions(unsigned index)
{
    char path[MAX_path_len];unsigned i,platform=Slot_GamePlatform(index);
    slot_version_count=1;snprintf(slot_version_names[0],SLOT_SHELF_NAME,"Original");
    if(!Slot_GameFolder(index,path))return;
    if(f_opendir(&dir,path)!=FR_OK)return;
    while(slot_version_count<SLOT_VERSIONS && f_readdir(&dir,&fileinfo)==FR_OK && fileinfo.fname[0]) {
        char best[100];
        if(Slot_Hidden(&fileinfo) || !(fileinfo.fattrib&AM_DIR) || strlen(fileinfo.fname)>=SLOT_SHELF_NAME)continue;
        snprintf(slot_path,sizeof(slot_path),"%s/%s",path,fileinfo.fname);
        if(f_opendir(&slot_subdir,slot_path)!=FR_OK)continue;
        best[0]=0;
        while(f_readdir(&slot_subdir,&slot_subinfo)==FR_OK && slot_subinfo.fname[0])
            if(!(slot_subinfo.fattrib&AM_DIR) && !Slot_Hidden(&slot_subinfo) && Slot_ROMPlatform(slot_subinfo.fname)==(int)platform &&
               strlen(slot_subinfo.fname)<sizeof(best) && (!best[0] || strcasecmp(slot_subinfo.fname,best)<0))
                snprintf(best,sizeof(best),"%s",slot_subinfo.fname);
        f_closedir(&slot_subdir);
        if(!best[0])continue;
        for(i=slot_version_count;i>1 && strcasecmp(slot_version_names[i-1],fileinfo.fname)>0;i--) {
            memcpy(slot_version_names[i],slot_version_names[i-1],SLOT_SHELF_NAME);
            memcpy(slot_version_files[i],slot_version_files[i-1],100);
        }
        snprintf(slot_version_names[i],SLOT_SHELF_NAME,"%s",fileinfo.fname);
        snprintf(slot_version_files[i],100,"%s",best);slot_version_count++;
    }
    f_closedir(&dir);
}
/* Folder, file name and size of what is about to be launched. */
static unsigned Slot_Target(unsigned index,unsigned version,char *folder,char *name,unsigned *size)
{
    char game[MAX_path_len];
    unsigned in_folder=Slot_GameFolder(index,game);
    if(in_folder && version && version<slot_version_count) {
        snprintf(folder,MAX_path_len,"%s/%s",game,slot_version_names[version]);
        snprintf(name,100,"%s",slot_version_files[version]);
    } else if(slot_platform==SLOT_FAVOURITES) {
        char *slash;
        snprintf(folder,MAX_path_len,"%s",Slot_FavouriteAt(index)->path);
        slash=strrchr(folder,'/');if(!slash)return 0;
        *slash=0;snprintf(name,100,"%s",slash+1);
    } else {
        *size=pFilename_buffer[index].filesize;
        snprintf(name,100,"%s",pFilename_buffer[index].filename);
        snprintf(folder,MAX_path_len,"%s",in_folder?game:slot_folder);
        if(*size!=SLOT_FOLDER_ENTRY)return 1;
    }
    snprintf(slot_path,sizeof(slot_path),"%s/%s",folder,name);
    if(f_open(&gfile,slot_path,FA_READ)!=FR_OK)return 0;
    *size=f_size(&gfile);f_close(&gfile);return 1;
}
static unsigned Slot_FavouritePath(unsigned index,char *path)
{
    char folder[MAX_path_len],name[100];unsigned size;int n;
    if(!Slot_Target(index,0,folder,name,&size))return 0;
    n=snprintf(path,MAX_path_len,"%s/%s",folder,name);
    return n>0 && n<MAX_path_len;
}
#endif
static void Slot_Scan(void)
{
    FRESULT result;
    SetPSRampage(0); Slot_ResetCache();
    slot_count=0; slot_warning=0; slot_skipped=0; slot_scan_error=0;
    if(!slot_busy){Slot_BlankShelf(); Slot_Present();}
    if(slot_platform==SLOT_FAVOURITES) {
        strcpy(slot_label,"Favourites");slot_shelf_total=0;
        slot_count=Slot_ScanFavourites();goto done;
    }
    result=Slot_ListShelves();
    slot_scan_missing=result==FR_NO_PATH || result==FR_NO_FILE;
    if(result!=FR_OK) slot_scan_error=!slot_scan_missing;
    if(slot_shelf[slot_platform]>=slot_shelf_total)slot_shelf[slot_platform]=0;
    snprintf(slot_folder,sizeof(slot_folder),"%s",slot_library[slot_platform]);
    slot_label[0]=0;
    if(slot_shelf_total) {
        const char *shelf=slot_shelf_names[slot_shelf[slot_platform]];
        if(shelf[0]) {
            snprintf(slot_folder,sizeof(slot_folder),"%s/%s",slot_library[slot_platform],shelf);
            snprintf(slot_label,sizeof(slot_label),"%s - %s",slot_platform_names[slot_platform],shelf);
        } else if(slot_shelf_total>1)snprintf(slot_label,sizeof(slot_label),"%s",slot_platform_names[slot_platform]);
    }
    if(strlen(slot_label)>38)strcpy(slot_label+35,"...");
    if(result!=FR_OK) goto done;
    result=f_opendir(&dir,slot_folder);
    if(result!=FR_OK) { slot_scan_error=result!=FR_NO_PATH && result!=FR_NO_FILE; goto done; }
    while(1) {
        unsigned size;const char *name;char folder_name[104];
        result=f_readdir(&dir,&fileinfo);
        if(result!=FR_OK || !fileinfo.fname[0]) break;
        Slot_BusyTick();
        if(Slot_Hidden(&fileinfo)) continue;
        if(fileinfo.fattrib&AM_DIR) {
            if(!slot_shelf_total || !slot_shelf_names[slot_shelf[slot_platform]][0])continue; /* those are shelves */
            if(strlen(fileinfo.fname)+strlen(Slot_Extension())>=sizeof(pFilename_temp.filename)) { slot_skipped++; continue; }
            snprintf(folder_name,sizeof(folder_name),"%.99s%s",fileinfo.fname,Slot_Extension());
            name=folder_name;size=SLOT_FOLDER_ENTRY;
        } else {
            if(!Slot_IsRom(fileinfo.fname))continue;
            if(strlen(fileinfo.fname)>=sizeof(pFilename_temp.filename)) { slot_skipped++; continue; }
            name=fileinfo.fname;size=fileinfo.fsize;
        }
        if(slot_count>=MAX_files) { slot_warning=1; continue; }
        Launcher_StoreFileRecord(slot_count++,name,size);
    }
    if(result!=FR_OK) slot_scan_error=1;
    f_closedir(&dir);
    Sort_file(slot_count);
 done:
    slot_counts[slot_platform]=slot_count;
    if(slot_index[slot_platform]>=slot_count)
        slot_index[slot_platform]=slot_platform==SLOT_FAVOURITES && slot_count?slot_count-1:0;
    folder_total=0; game_total_SD=slot_count; recents_view_active=0;
    Slot_LoadStars();
    if(slot_platform!=SLOT_FAVOURITES) {
        snprintf(currentpath,sizeof(currentpath),"%s",slot_folder);
        f_chdir(currentpath);
    }
    Slot_ReadTitle(); Slot_FillCache();
}
static unsigned Slot_ShelfAvailable(void)
{
    FRESULT result=Slot_ListShelves();
    if(result!=FR_OK)return result!=FR_NO_PATH && result!=FR_NO_FILE;
    return slot_shelf_total!=0;
}
/* Up/Down: the next folder of this system. */
static unsigned Slot_ChangeFolder(int direction)
{
    unsigned now,next;
    if(slot_platform==SLOT_FAVOURITES || slot_shelf_total<2)return 0;
    now=slot_shelf[slot_platform];
    Slot_ClearNav();
    next=(now+(direction>0?1:slot_shelf_total-1))%slot_shelf_total;
    slot_shelf_index[slot_platform][now]=slot_index[slot_platform];
    slot_shelf[slot_platform]=next;slot_index[slot_platform]=slot_shelf_index[slot_platform][next];
    slot_config_dirty=1;Slot_Busy(1);Slot_Scan();slot_busy=0;return 1;
}
static unsigned Slot_ChangeShelf(int direction)
{
    unsigned original=slot_platform,n;
    Slot_ClearNav();
    for(n=1;n<SLOT_SHELF_COUNT;n++) {
        slot_platform=(original+(direction>0?n:SLOT_SHELF_COUNT-n))%SLOT_SHELF_COUNT;
        Slot_Busy(0);
        if(slot_platform==SLOT_FAVOURITES?Slot_ScanFavourites()!=0:Slot_ShelfAvailable()) {
            if(slot_platform!=SLOT_FAVOURITES)slot_last_platform=slot_platform;
            slot_config_dirty=1;Slot_Busy(1);Slot_Scan();slot_busy=0;return 1;
        }
    }
    slot_platform=original;slot_busy=0;
    /* The skipped systems replaced the folder list: read this one again. */
    if(original!=SLOT_FAVOURITES)Slot_ListShelves();
    return 0;
}
static unsigned Slot_ShowFavourites(void)
{
    unsigned original=slot_platform;
    slot_platform=SLOT_FAVOURITES;
    Slot_Busy(0);
    if(!Slot_ScanFavourites()){slot_platform=original;slot_busy=0;return 0;}
    slot_config_dirty=1;Slot_Scan();slot_busy=0;return 1;
}
static unsigned Slot_FavouriteKey(void)
{
    unsigned removed,index=slot_index[slot_platform];
    unsigned platform=Slot_GamePlatform(index);
    const char *message=Slot_ToggleFavourite(index,&removed);
    if(removed && slot_platform==SLOT_FAVOURITES){
        Slot_ClearNav();
        if(slot_favourite_list_valid){
            unsigned i;
            slot_count=--slot_favourite_count;
            memmove(slot_favourite_order+index,slot_favourite_order+index+1,
                    (slot_count-index)*sizeof(*slot_favourite_order));
            for(i=0;i<SLOT_CACHE_SLOTS;i++)if(slot_cache[i].valid){
                if(slot_cache[i].index==(int)index)slot_cache[i].valid=0;
                else if(slot_cache[i].index>(int)index)slot_cache[i].index--;
            }
            if(index>=slot_count)slot_index[slot_platform]=slot_count?slot_count-1:0;
        }else Slot_Scan();
        if(!slot_count){
            slot_platform=slot_last_platform=platform;
            Slot_Scan();
            if(!slot_count)Slot_ChangeShelf(1);
        }
        slot_config_dirty=1;
        if(slot_remember)Slot_SaveConfig();
        Slot_Toast(message);
        return 1;
    }
    Slot_LoadStars();
    {
        unsigned i;
        for(i=0;i<SLOT_CACHE_SLOTS;i++)if(slot_cache[i].valid && slot_cache[i].index==(int)index){
            slot_cache[i].valid=0;Slot_InvalidateFastSource(Slot_CachedPixels(&slot_cache[i]));
        }
    }
    Slot_FillCache();
    Slot_Toast(message);
    return 0;
}
#ifndef SLOT_EVERDRIVE_PRO
#include "slot_shoulder.h"
#endif
/* The game's title, and the version when it isn't the original, above the
   loading spinner. Drawn into the last insert frame: the card is busy after it. */
static void Slot_LoadingNames(void)
{
    char lines[3][37];
    const char *text=slot_title;
    unsigned count=0,version_line=3,i,width=0,columns=slot_chunky_font?28:36;
    int y;
    while(*text && count<2) {
        unsigned length=strlen(text),cut=length;
        if(length>columns) {
            cut=columns;
            while(cut && text[cut]!=' ') cut--;
            if(!cut) cut=columns;
        }
        snprintf(lines[count++],sizeof(lines[0]),"%.*s",(int)cut,text);
        text+=cut;
        while(*text==' ') text++;
    }
#ifndef SLOT_EVERDRIVE_PRO
    if(slot_launch_version && slot_launch_version<slot_version_count) {
        char label[SLOT_SHELF_NAME];
        Slot_PlainName(slot_version_names[slot_launch_version],label,sizeof(label),1,0);
        if(label[0]) {
            version_line=count;
            snprintf(lines[count++],sizeof(lines[0]),"%.*s",(int)columns,label);
        }
    }
#endif
    if(!count) return;
    for(i=0;i<count;i++) if(Slot_TextWidth(lines[i])>width) width=Slot_TextWidth(lines[i]);
    y=55-(int)count*13;
    if(Slot_TitleShown()) Slot_BackgroundRange(128,141); /* not twice */
    Slot_Rect(120-(int)width/2-6,y-3,width+12,count*13+5,SLOT_RGB(36,36,41));
    for(i=0;i<count;i++)
        Slot_Centred(lines[i],y+(int)i*13,
                     i==version_line?SLOT_RGB(181,183,177):0x7fff);
    slot_redraw_top=0; slot_redraw_bottom=160;
}
static void Slot_ShowVersion(unsigned index,unsigned version);
static void Slot_Play(void)
{
    unsigned frame,start,sounded=0,index,record,platform;char shelf_name[100];
    if(!slot_count) return;
    index=slot_index[slot_platform];platform=Slot_GamePlatform(index);
    /* The loader reads a file record; favourites have none, so borrow the first. */
    record=slot_platform==SLOT_FAVOURITES?0:index;
    if(slot_launch_version)Slot_ShowVersion(slot_index[slot_platform],slot_launch_version);
    Slot_ClearNav();
    /* Start from the displayed cache. Card access belongs after the insert. */
    if(slot_animations) {
        /* The first frame is a full repaint: the B screen leaves text at the top. */
        slot_partial_motion=0;start=slot_vblanks;
        do {
            unsigned elapsed=slot_vblanks-start+1;
            if(!sounded && elapsed>=SLOT_INSERT_FRAMES-6){UIAudio_PlaySfx(UI_SFX_LAUNCH);sounded=1;}
            frame=elapsed>=SLOT_INSERT_FRAMES?256:elapsed*256/SLOT_INSERT_FRAMES;
            Slot_DrawShelf(slot_index[slot_platform],0,frame,0);
            if(frame==256)Slot_LoadingNames();
            Slot_Present();UIAudio_Update();
            slot_partial_motion=1;
        }while(frame<256);
        slot_partial_motion=0;
    } else {UIAudio_PlaySfx(UI_SFX_LAUNCH);Slot_DrawShelf(slot_index[slot_platform],0,256,0);Slot_LoadingNames();Slot_Present();}
    slot_loading_dark=Slot_LoadingDark();
    Launcher_BeginLaunchScreen();
    Slot_CancelArt();
    slot_config_dirty=1;
    if(!Slot_SaveConfig()) {
        Launcher_EndLaunchIndicator();
        Slot_Message("Settings could not be saved","B: return");wait_btn();
        Slot_DrawShelf(slot_index[slot_platform],0,256,0);Slot_Present();
        Launcher_BeginLaunchScreen();
    }
    gl_boot_mode_pref=slot_addon?2:1;
#ifndef SLOT_EVERDRIVE_PRO
    {
        char folder[MAX_path_len],name[100];unsigned size,version=slot_launch_version;
        slot_launch_version=0;
        if(!Slot_Target(index,version,folder,name,&size)) {
            Launcher_EndLaunchIndicator();
            Slot_Message("The game file is missing","B: return");wait_btn();
            slot_frame=(uint16_t*)pReadCache;Slot_Scan();return;
        }
        snprintf(shelf_name,sizeof(shelf_name),"%s",Slot_GameFilename(index));
        Slot_ArmReturn(shelf_name,platform,
                       Slot_ReturnOptions(gl_reset_on,slot_return_key,slot_menu_keys));
        snprintf(currentpath,sizeof(currentpath),"%s",folder);f_chdir(currentpath);
        Launcher_StoreFileRecord(record,name,size);
    }
#endif
    if(platform==0){
        char path[256];SlotGameOptions game;
        int n=snprintf(path,sizeof(path),"%s/%s",currentpath,pFilename_buffer[record].filename);
        if(n<=0 || n>=sizeof(path) || (!Slot_GameLoad(path,&game) || !Slot_GamePrepareSave(&game))){
            Launcher_EndLaunchIndicator();Slot_Message("Game options unavailable","Check the SD card");wait_btn();
            Slot_ArmReturn("",3,0);
            slot_frame=(uint16_t*)pReadCache;Slot_Scan();return;
        }
        if(game.features)gl_boot_mode_pref=game.features==1?2:1;
    }
#ifdef SLOT_EVERDRIVE_PRO
    Slot_ArmReturn(pFilename_buffer[slot_index[slot_platform]].filename,slot_platform,
                   Slot_ReturnOptions(gl_reset_on,slot_return_key,slot_menu_keys));
#endif
#ifdef __arm__
    Slot_SetAddonOptions(slot_theme,slot_return_key,slot_menu_keys);
#endif
    /* Stock DS Style copies the chosen filename into EWRAM before game loading
       overwrites PSRAM. Keep its save, patch, emulator and hardware boot paths. */
    launcher_carousel_animations=0; launcher_active_page=SD_list;
    SD_list_MENU(record,0,0xBB);
    slot_favourite_list_valid=0; /* Loading can overwrite the PSRAM tables. */
    Slot_ArmReturn("",3,0);
    Launcher_EndLaunchIndicator();
    slot_frame=(uint16_t*)pReadCache;
    SetMode(MODE_3|BG2_ENABLE); Slot_Scan();
}
static unsigned Slot_RefreshClock(void);
#include "slot_start.h"
#include "slot_help.h"
#include "slot_appearance.h"
#ifdef SLOT_EVERDRIVE_PRO
#include "settings.h"
#else
#include "slot_cartridge_settings.h"
#endif
#ifndef SLOT_EVERDRIVE_PRO
static void Slot_NorScreen(const char *first,const char *second,const char *third)
{
    Slot_Background();
    Slot_Centred(first,52,Slot_Ink()); Slot_Centred(second,74,Slot_Ink());
    Slot_Centred(third,96,Slot_Ink()); Slot_Present();
}
/* Select on the back of a GBA cart. Ends at a "switch off" screen, so nothing
   else can replace the loaded save before the switch is moved. */
static void Slot_SendToNor(unsigned version)
{
    char folder[MAX_path_len],name[100];
    unsigned size,armed=0,down,result;
    if(!Slot_Target(slot_index[slot_platform],version,folder,name,&size)) {
        Slot_Message("The game file is missing","B: return"); wait_btn(); return;
    }
    Slot_NorScreen("Put this game in NOR?","It replaces what is there","A: yes   B: cancel");
    while(1) {
        VBlankIntrWait(); UIAudio_Update(); scanKeys();
        if(!armed) { armed=!keysHeld(); continue; }
        down=keysDown();
        if(down&KEY_B) { UIAudio_PlayBack(); return; }
        if(down&KEY_A) break;
    }
    Slot_NorScreen("Writing to NOR","Do not switch off","");
    Slot_CancelArt();
    UIAudio_StopForSharedBufferUse();
    result=Slot_PrepareNor(folder,name);
    slot_frame=(uint16_t*)pReadCache;
    SetMode(MODE_3|BG2_ENABLE);
    if(!result) {
        Slot_NorScreen("Ready for Mode B","Switch off, then move","the switch to B");
        while(1) VBlankIntrWait();
    }
    if(result==1) Slot_NorScreen("A save is still waiting","Restart to write it back","B: return");
    else if(result==3) Slot_NorScreen("Save not loaded","Do not use Mode B yet","B: return");
    else Slot_NorScreen("Could not write to NOR","Do not use Mode B yet","B: return");
    wait_btn();
    slot_favourite_list_valid=0;
    Slot_Scan();
}
#endif
static unsigned slot_menu_version;
#define Slot_MenuPlatform() Slot_GamePlatform(slot_index[slot_platform])
/* The copy the B menu is showing; each keeps its own features and save type. */
static unsigned Slot_OptionsPath(char path[256])
{
    char folder[MAX_path_len],name[100];unsigned size;int n;
    if(!slot_count || Slot_MenuPlatform()!=0)return 0;
    if(!Slot_Target(slot_index[slot_platform],slot_menu_version,folder,name,&size))return 0;
    n=snprintf(path,256,"%s/%s",folder,name);
    return n>0 && n<256;
}
#ifndef SLOT_EVERDRIVE_PRO
#include "slot_box.h"
#include "slot_box_view.h"
#include "slot_box_close.h"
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
    char big[256];
    SlotBox box;BoxViewState state={0};UINT got=0;unsigned size,good,closeups=0;int face;
    Slot_BoxPath(path,sizeof(path));
    Slot_Stem(slot_index[slot_platform],stem,sizeof(stem));
    strcpy(big,path);strcpy(big+strlen(big)-3,"big"); /* the close-ups, if made */
    if(f_open(&gfile,big,FA_READ)==FR_OK) {
        unsigned char head[8];
        if(f_read(&gfile,head,sizeof(head),&got)==FR_OK) closeups=Big_Faces(head,got);
        f_close(&gfile);
    }
    while(1) {
        /* a close-up uses the same memory, so the box is read again after one */
        good=0;
        if(f_open(&gfile,path,FA_READ)==FR_OK) {
            size=f_size(&gfile);
            if(size<=BOX_FILE_LIMIT && f_read(&gfile,data,size,&got)==FR_OK && got==size)
                good=Box_Parse(&box,data,size);
            f_close(&gfile);
        }
        if(!good) break;
        face=Box_View(&box,stem,&state,closeups);
        if(face<0) break;
        good=0;
        if(f_open(&gfile,big,FA_READ)==FR_OK) {
            good=Box_CloseUp(&gfile,face);
            f_close(&gfile);
        }
        if(!good) closeups&=~(1u<<face); /* unreadable: just the box for this one */
    }
    Slot_InvalidateFast();
    if(!good){Box_Leave();Slot_Message("Box art could not be read","B: return");wait_btn();}
}
#endif
#include "slot_game_menu.h"
static void Slot_ShowAbout(void)
{
    unsigned armed=0;
    Slot_About();Slot_Present();
    while(1) {
        VBlankIntrWait();UIAudio_Update();scanKeys();
        if(Slot_DialogCanClose(&armed,keysHeld(),keysDown()))return;
    }
}
static const char *const slot_setting_labels[]={"Appearance","Skeuomorphic","Animation","Wrap carousel","UI sounds","Boot mode","Hold to return","Save states","Sleep patch","Remember shelf","Start shelf","Show clock","Font","Show titles","Set date and time","Cartridge settings","In-game hotkeys","Help","About"};
static void Slot_ShowHelp(void)
{
    Slot_RunHelp(slot_setting_labels,sizeof(slot_setting_labels)/sizeof(*slot_setting_labels),
                 gl_reset_on?slot_return_key:0,slot_menu_keys);
}
static void Slot_HotkeysMenu(void)
{
    static const char *const labels[]={"Return button","Menu button 1","Menu button 2"};
    unsigned keys[]={slot_return_key,slot_menu_keys&-slot_menu_keys,0};
    unsigned armed=0,selected=0,dirty=1;
    keys[2]=slot_menu_keys^keys[1];
    while(1) {
        unsigned down,repeat;
        if(dirty) {
            const char *values[]={Slot_KeyName(keys[0]),Slot_KeyName(keys[1]),Slot_KeyName(keys[2])};
            Slot_SettingsPage("In-game hotkeys",labels,values,3,selected);
            Slot_Centred("Left/Right: edit B: back",117,Slot_PanelInk());
            Slot_PresentHelp(labels[selected]);dirty=0;
        }else Slot_TickHelp(labels[selected]);
        VBlankIntrWait();UIAudio_Update();scanKeys();
        if(!armed){armed=!keysHeld();continue;}
        down=keysDown();repeat=keysDownRepeat()|down;
        if(down&KEY_B)return;
        if(repeat&KEY_UP){selected=(selected+2)%3;dirty=1;}
        if(repeat&KEY_DOWN){selected=(selected+1)%3;dirty=1;}
        if(repeat&(KEY_LEFT|KEY_RIGHT)){
            unsigned key=keys[selected],other=selected?keys[3-selected]:0;
            do{
                if(repeat&KEY_LEFT)key=key==1?512:key>>1;
                else key=key==512?1:key<<1;
            }while(other && !Slot_MenuKeysValid(key|other));
            keys[selected]=key;
            slot_return_key=keys[0];slot_menu_keys=keys[1]|keys[2];
            slot_config_dirty=1;dirty=1;
        }
    }
}
static void Slot_SettingsMenu(void)
{
#ifdef SLOT_EVERDRIVE_PRO
    SlotEd_SettingsMenu();
#else
    const char *const *labels=slot_setting_labels;
    enum { total=sizeof(slot_setting_labels)/sizeof(*slot_setting_labels) };
    const char *values[total];unsigned selected=0,dirty=1;
    Slot_ClearNav();
    while(1) {
        unsigned down,repeat;
        if(dirty) {
            values[0]=Slot_ThemeName();
            values[1]=slot_skeuo?"On":"Off";values[2]=slot_animations?"On":"Off";values[3]=slot_wrap?"On":"Off";
            values[4]=launcher_sounds_enabled?"On":"Off";values[5]=slot_addon?"Addons":"Clean";
            values[6]=gl_reset_on?"On":"Off";values[7]=gl_rts_on?"On":"Off";values[8]=gl_sleep_on?"On":"Off";
            values[9]=slot_remember?"On":"Off";values[10]=Slot_StartName();values[11]=slot_clock_visible?"On":"Off";
            values[12]=slot_chunky_font?"Chunky":"Thin";values[13]=slot_show_titles?"On":"Off";
            values[14]=">";values[15]=">";values[16]=">";values[17]="";values[18]="";
            Slot_Settings(labels,values,total,selected);Slot_HelpRow(labels[selected]);
            slot_redraw_top=0;slot_redraw_bottom=160;Slot_Present();dirty=0;
        }else if(Slot_HelpMoved(labels[selected])){
            Slot_HelpRow(labels[selected]);slot_redraw_top=SLOT_HELP_Y;slot_redraw_bottom=SLOT_HELP_Y+12;
            Slot_Present();slot_redraw_top=0;slot_redraw_bottom=160;
        }
        VBlankIntrWait();UIAudio_Update();scanKeys();down=keysDown();repeat=keysDownRepeat()|down;
        if(slot_vblanks%60==0 && Slot_RefreshClock())dirty=1;
        if(down&KEY_B) {
            if(!Slot_SaveConfig()){Slot_Message("Settings write failed","Check card space");wait_btn();}
            Slot_ResetCache();Slot_FillCache();Slot_ClearNav();return;
        }
        if(repeat&KEY_UP){selected=selected?selected-1:total-1;dirty=1;}
        if(repeat&KEY_DOWN){selected=(selected+1)%total;dirty=1;}
        if(down&(KEY_A|KEY_LEFT|KEY_RIGHT)) {
            if(selected<=13)slot_config_dirty=1;
            dirty=1;
            switch(selected) {
                case 0:if(down&KEY_A){Slot_AppearanceMenu();Slot_ClearNav();}else{Slot_CycleTheme(down&KEY_LEFT?-1:1);Slot_ApplyTimeTheme(slot_time);}break;
                case 1:slot_skeuo^=1;break;case 2:slot_animations^=1;break;case 3:slot_wrap^=1;break;
                case 4:launcher_sounds_enabled^=1;break;case 5:slot_addon^=1;break;
                case 6:gl_reset_on^=1;break;case 7:gl_rts_on^=1;break;case 8:gl_sleep_on^=1;break;
                case 9:slot_remember^=1;break;
                case 10:Slot_ToggleStart();break;
                case 11:slot_clock_visible^=1;break;
                case 12:slot_chunky_font^=1;break;
                case 13:slot_show_titles^=1;break;
                case 14:if(down&KEY_A)Slot_ClockMenu();break;
                case 15:if(down&KEY_A)Slot_CartridgeSettings();break;
                case 16:Slot_HotkeysMenu();break;
                case 17:Slot_ShowHelp();break;
                case 18:Slot_ShowAbout();break;
            }
            if(selected<=13)Slot_SaveConfig();
        }
    }
#endif
}
static unsigned Slot_RefreshClock(void)
{
    unsigned char time[3];char next[6];unsigned hh,mm;
    rtc_enable();rtc_gettime(time);rtc_disenable();
    hh=UNBCD(time[0]&0x3f);mm=UNBCD(time[1]&0x7f);
    if(hh>23 || mm>59)strcpy(next,"--:--");else snprintf(next,sizeof(next),"%02u:%02u",hh,mm);
    {unsigned theme=slot_theme;Slot_ApplyTimeTheme(next);
     if(!strcmp(next,slot_time) && theme==slot_theme)return 0;}
    memcpy(slot_time,next,6);return 1;
}
#ifndef SLOT_EVERDRIVE_PRO
#include "slot_split.h"
#endif
static void Slot_EjectReplay(void)
{
    unsigned start,elapsed,frame;
    Slot_ClearNav();slot_partial_motion=0;
    Slot_DrawShelf(slot_index[slot_platform],0,256,0);Slot_Present();
#ifdef __arm__
    Slot_FadeIn();
#endif
    if(slot_animations) {
        start=slot_vblanks;
        while(slot_vblanks-start<SLOT_EJECT_HOLD_FRAMES){VBlankIntrWait();UIAudio_Update();}
        UIAudio_PlaySfx(UI_SFX_EJECT);start=slot_vblanks;
        do {
            elapsed=slot_vblanks-start+1;
            frame=elapsed>=SLOT_EJECT_FRAMES?0:(SLOT_EJECT_FRAMES-elapsed)*256/SLOT_EJECT_FRAMES;
            Slot_DrawShelf(slot_index[slot_platform],0,frame,0);Slot_Present();UIAudio_Update();
        }while(frame);
    } else {UIAudio_PlaySfx(UI_SFX_EJECT);Slot_DrawShelf(slot_index[slot_platform],0,0,0);Slot_Present();}
    slot_return_pending=0;
    /* The Select that requested the reboot must not enter another UI action. */
    scanKeys();
}
/* The cart that launched the running game. */
static unsigned Slot_ReturnMatches(unsigned i)
{
    return Slot_GamePlatform(i)==slot_return_platform && !strcasecmp(Slot_GameFilename(i),slot_return_filename);
}
static unsigned Slot_SelectReturnCart(void)
{
    unsigned i=slot_index[slot_platform];
    if(i>=slot_count || !Slot_ReturnMatches(i))
        for(i=0;i<slot_count;i++)if(Slot_ReturnMatches(i))break;
    if(i==slot_count)return 0;
    slot_index[slot_platform]=i;Slot_ReadTitle();Slot_FillCache();
    return 1;
}
static void Slot_Run(void)
{
    unsigned redraw=1,nav_index,steps,ejected=0;int pose=0,last_pose=0,last_base=0;
    slot_frame=(uint16_t*)pReadCache;slot_platform=0;slot_toast=0;slot_favourite_list_valid=0;
#if defined(__arm__) && !defined(SLOT_EVERDRIVE_PRO)
    /* Offline-test diagnostic only, after the backend has recovered saves.
       A loader that clears EWRAM must fail closed rather than eject on boot. */
    if(slot_return_request_seen) {
        const char *message=slot_return_save_failed?"Eject skipped: game save write-back is still pending.\n":
            slot_return_pending?"ROM return accepted: warm cookie matched.\n":
            "Eject skipped: SRAM request found, but the powered-session cookie was missing or changed.\n";
        UINT written;
        f_mkdir("/SYSTEM");f_mkdir(SLOT_DIR);
        if(f_open(&gfile,SLOT_DIR "/RETURN.TXT",FA_CREATE_ALWAYS|FA_WRITE)==FR_OK){
            f_write(&gfile,message,strlen(message),&written);f_close(&gfile);
        }
    }
#endif
    gl_show_Thumbnail=LAUNCHER_VIEW_LIST;launcher_sounds_enabled=1;gl_reset_on=1;
    Slot_ReadUsername();Slot_ReadConfig();Slot_ReadCustomTheme();Slot_RefreshClock();
    if(!slot_return_pending)Slot_ApplyStart();
    if(slot_return_pending)
        slot_platform=slot_last_shelf==SLOT_FAVOURITES?SLOT_FAVOURITES:slot_return_platform;
    Slot_Scan();setRepeat(10,4);
    if(slot_return_pending) {
        slot_return_pending=Slot_SelectReturnCart();
        if(slot_platform==SLOT_FAVOURITES && !slot_return_pending){
            slot_platform=slot_return_platform;Slot_Scan();
            slot_return_pending=Slot_SelectReturnCart();
        }
    }
    if(!slot_count && !Slot_ChangeShelf(1) && slot_platform==SLOT_FAVOURITES){
        slot_platform=slot_last_platform;Slot_Scan();
    }
    if(!slot_count)Slot_Empty(slot_platform==SLOT_FAVOURITES?"Favourites":slot_library[slot_platform],slot_scan_error?"SD read error":0);
    else if(slot_return_pending){Slot_EjectReplay();ejected=1;}
    else Slot_DrawShelf(slot_index[slot_platform],0,0,0);
    Slot_PresentShelf();
#ifdef __arm__
    if(!ejected)Slot_FadeIn();
#endif
    redraw=0;last_base=(int)slot_index[slot_platform];
    Slot_ResumeNav(slot_count,slot_index[slot_platform],slot_wrap,slot_animations);
    while(1) {
        unsigned down,art_changed=slot_art_changed;int base,fraction,modal=0;
        slot_art_changed=0;
        UIAudio_Update();scanKeys();down=keysDown();
        Slot_NavSnapshot(&nav_index,&pose,&steps);
        if(slot_index[slot_platform]!=nav_index){slot_index[slot_platform]=nav_index;slot_config_dirty=1;Slot_ReadTitle();slot_title_start=slot_vblanks;}
        if(slot_vblanks%60==0 && Slot_RefreshClock())redraw=1;
        /* Persist at launch or when leaving Settings. FAT rename/sync work
           must never block a new carousel tap after the spring settles. */
#ifndef SLOT_EVERDRIVE_PRO
        if(slot_toast && slot_vblanks-slot_toast_start>=60){slot_toast=0;redraw=1;}
        if(Slot_ShoulderKeys(down,keysHeld())) {
            modal=1;
#else
        if(down&(KEY_L|KEY_R)) {
            Slot_CancelArt();Slot_ClearNav();Slot_ChangeShelf(down&KEY_L?-1:1);modal=1;
#endif
        } else if(down&(KEY_UP|KEY_DOWN)) {
            Slot_CancelArt();Slot_ClearNav();Slot_ChangeFolder(down&KEY_UP?-1:1);modal=1;
        } else if(down&KEY_START) {
            Slot_CancelArt();Slot_ClearNav();Slot_SettingsMenu();modal=1;
        } else if(down&KEY_B) {
#ifdef SLOT_EVERDRIVE_PRO
            SlotEd_NativeMenu();
#else
            if(slot_platform==SLOT_FAVOURITES){Slot_LeaveFavourites();modal=1;}
#endif
#ifdef SLOT_EVERDRIVE_PRO
        } else if(down&KEY_SELECT) {
            SlotEd_NativeMenu();
#endif
        } else if(down&KEY_A) {if(Slot_PickVersion())Slot_Play();modal=1;}
#ifndef SLOT_EVERDRIVE_PRO
        if(down&(KEY_UP|KEY_DOWN|KEY_START|KEY_B|KEY_A))slot_toast=0;
#endif
        if(modal){slot_title_start=slot_vblanks;Slot_ResumeNav(slot_count,slot_index[slot_platform],slot_wrap,slot_animations);nav_index=slot_index[slot_platform];pose=0;redraw=1;}
        base=(int)nav_index+(pose>>8);fraction=pose-(pose>>8)*256;
        if(redraw || art_changed || pose!=last_pose || base!=last_base) {
            slot_partial_motion=!redraw;
            if(!slot_count)Slot_Empty(slot_platform==SLOT_FAVOURITES?"Favourites":slot_library[slot_platform],slot_scan_error?"SD read error":0);
            else Slot_DrawShelf(base,fraction,0,0);
            Slot_PresentShelf();slot_partial_motion=0;redraw=0;last_pose=pose;last_base=base;
        } else if(Slot_TitleShown() && Slot_TitleScroll()!=slot_title_offset){
            Slot_DrawTitle();Slot_Present(); /* only rows 128..140 are copied */
        } else VBlankIntrWait();
        /* Start the next off-screen image half a cart earlier while keeping
           all four potentially visible GB carts resident. */
        Slot_RequestArtAround(base+(fraction>=128));Slot_PumpArt();
    }
}
#endif
