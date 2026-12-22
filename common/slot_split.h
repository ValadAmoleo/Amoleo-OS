#ifndef SLOT_SPLIT_H
#define SLOT_SPLIT_H

/* A on a game with other versions: the cartridge lifts and splits into one per
   version, each named. Left/Right chooses, A drops that one in, B closes it. */
#define SLOT_SPLIT_FRAMES 12
#define SLOT_SPLIT_BANKS 5
_Static_assert(SLOT_SPLIT_BANKS<=SLOT_CACHE_SLOTS,"Version art needs cache banks");

/* The first of the three versions on screen. */
static unsigned Slot_SplitFirst(unsigned chosen)
{
    unsigned first;
    if(slot_version_count<=3)return 0;
    first=chosen?chosen-1:0;
    return first+3>slot_version_count?slot_version_count-3:first;
}

/* The version's name under its cartridge, on up to two lines. */
static void Slot_SplitLabel(const char *name,int x,int y,int w,unsigned chosen)
{
    char line[2][20];
    unsigned count=0,columns=(unsigned)w/6,i;
    const char *text=name;
    if(columns>19)columns=19;
    while(*text && count<2) {
        unsigned length=strlen(text),cut=length;
        if(length>columns) {
            cut=columns;
            while(cut && text[cut]!=' ')cut--;
            if(!cut || count==1)cut=columns;
        }
        snprintf(line[count],sizeof(line[0]),"%.*s",(int)cut,text);
        text+=cut;
        while(*text==' ')text++;
        count++;
    }
    if(*text && count==2){i=strlen(line[1]);if(i>2){line[1][i-1]='.';line[1][i-2]='.';}}
    if(chosen)Slot_Rect(x,y-2,w,(int)count*12+3,SLOT_RGB(36,36,41));
    for(i=0;i<count;i++)
        Slot_Text(line[i],x+w/2-(int)Slot_TextWidth(line[i])/2,y+(int)i*12,chosen?0x7fff:Slot_Ink());
}

/* A version's cartridge, drawn into a cache bank: its own label art where the
   card has it (named after its ROM), otherwise the original's. A folder named
   for a region, such as [Japan], flies that flag. */
static const uint16_t *Slot_VersionArt(unsigned index,unsigned version,unsigned bank)
{
    uint16_t *pixels=(uint16_t*)(SLOT_CACHE_BASE+bank*SLOT_CACHE_STRIDE);
    unsigned platform=Slot_GamePlatform(index),found=0;
    slot_cache[bank].valid=0;
    if(version && version<slot_version_count) {
        char *dot;
        snprintf(slot_line,sizeof(slot_line),"%s",slot_version_files[version]);
        dot=strrchr(slot_line,'.');if(dot)*dot=0;
        snprintf(slot_path,sizeof(slot_path),SLOT_DIR "/%s/%s/%s.bmp",slot_skeuo?"CARTS":"CARTS_FLAT",slot_platform_names[platform],slot_line);
        found=Slot_LoadBMP(slot_path,pixels,platform);
    }
    Slot_Stem(index,slot_line,sizeof(slot_line));
    if(!found) {
        snprintf(slot_path,sizeof(slot_path),SLOT_DIR "/%s/%s/%s.bmp",slot_skeuo?"CARTS":"CARTS_FLAT",slot_platform_names[platform],slot_line);
        if(!Slot_LoadBMP(slot_path,pixels,platform))Slot_LoadFallback(pixels,slot_line,platform);
    }
    slot_flag_override=SLOT_NO_FLAG;
    if(version && version<slot_version_count) {
        const char *close=strchr(slot_version_names[version],']');
        if(close) {
            snprintf(slot_line,sizeof(slot_line),"%.*s.txt",(int)(close+1-slot_version_names[version]),slot_version_names[version]);
            slot_flag_override=Slot_TagRegion(slot_line);
        }
    }
    Slot_Badges(pixels,index);
    slot_flag_override=SLOT_NO_FLAG;
    Slot_InvalidateFastSource(pixels);
    return pixels;
}
static void Slot_DropArt(void)
{
    unsigned i;
    for(i=0;i<SLOT_CACHE_SLOTS;i++)slot_cache[i].valid=0;
}
/* The shelf's centre cartridge becomes this version's, ready to insert. */
static void Slot_ShowVersion(unsigned index,unsigned version)
{
    Slot_CancelArt();Slot_DropArt();
    Slot_VersionArt(index,version,0);
    slot_cache[0].index=(int)index;slot_cache[0].missing=0;slot_cache[0].valid=1;
}

/* open runs from 0 (one cartridge, at rest) to 256 (fully split). art holds
   each version's picture, by version number modulo SLOT_SPLIT_BANKS. */
static void Slot_SplitDraw(const uint16_t *const *art,unsigned platform,unsigned chosen,unsigned open)
{
    const int full_w=(int)slot_widths[platform],full_h=(int)slot_heights[platform];
    const int rest_y=platform==0?116-full_h:126-full_h;
    const unsigned shown=slot_version_count<3?slot_version_count:3;
    const int w=shown==2?(platform==0?106:76):(platform==0?74:60);
    const int h=full_h*w/full_w;
    const int centre=platform==0?66:62;
    const int gap=shown==2?10:5;
    const int left=120-((int)shown*w+((int)shown-1)*gap)/2;
    const unsigned font=slot_chunky_font;
    unsigned first=Slot_SplitFirst(chosen),pass,i;
    char heading[37];
    slot_chunky_font=0;
    Slot_BlankShelf();
    snprintf(heading,sizeof(heading),"%.36s",slot_title);
    Slot_Centred(heading,4,Slot_Ink());
    /* The chosen one last, so it is on top while they overlap. */
    for(pass=0;pass<2;pass++)for(i=first;i<first+shown;i++) {
        int x,y,cw,ch;
        if((i==chosen)!=pass)continue;
        x=left+(int)(i-first)*(w+gap);
        y=centre-h/2-(i==chosen?7:0);
        cw=full_w+(w-full_w)*(int)open/256;
        ch=full_h+(h-full_h)*(int)open/256;
        x=(120-full_w/2)+(x-(120-full_w/2))*(int)open/256;
        y=rest_y+(y-rest_y)*(int)open/256;
        Slot_Image(art[i%SLOT_SPLIT_BANKS],full_w,full_h,x,y,cw,ch);
        if(open==256)Slot_SplitLabel(slot_version_names[i],x,centre+h/2+4,w,i==chosen);
    }
    if(open==256 && slot_version_count>shown) {
        snprintf(heading,sizeof(heading),"%u of %u",chosen+1,slot_version_count);
        Slot_Centred(heading,128,Slot_Ink());
        if(first)Slot_Text("<",6,128,Slot_Ink());
        if(first+shown<slot_version_count)Slot_Text(">",228,128,Slot_Ink());
    }
    slot_chunky_font=font;
    slot_redraw_top=0;slot_redraw_bottom=160;
}

static void Slot_SplitMove(const uint16_t *const *art,unsigned platform,unsigned chosen,unsigned opening)
{
    unsigned start=slot_vblanks,frame;
    if(!slot_animations)return;
    do {
        unsigned elapsed=slot_vblanks-start+1;
        frame=elapsed>=SLOT_SPLIT_FRAMES?256:elapsed*256/SLOT_SPLIT_FRAMES;
        Slot_SplitDraw(art,platform,chosen,opening?frame:256-frame);
        Slot_Present();UIAudio_Update();
    } while(frame<256);
}

/* 1 to launch, with slot_launch_version set; 0 if the player backed out. */
static unsigned Slot_PickVersion(void)
{
    unsigned index,platform,chosen=0,armed=0,dirty=2,down,held[SLOT_SPLIT_BANKS],i;
    const uint16_t *art[SLOT_SPLIT_BANKS]={0};
    if(!slot_count)return 0;
    index=slot_index[slot_platform];platform=Slot_GamePlatform(index);
    slot_launch_version=0;
    Slot_CancelArt();
    Slot_ListVersions(index);
    if(slot_version_count<2)return 1;
    Slot_ClearNav();Slot_DropArt();
    for(i=0;i<SLOT_SPLIT_BANKS;i++)held[i]=SLOT_VERSIONS;
    UIAudio_PlaySfx(UI_SFX_MOVE);
    while(1) {
        if(dirty){
            /* Read the card before drawing: the frame shares its buffer. */
            unsigned first=Slot_SplitFirst(chosen);
            for(i=first;i<first+3 && i<slot_version_count;i++)if(held[i%SLOT_SPLIT_BANKS]!=i) {
                art[i%SLOT_SPLIT_BANKS]=Slot_VersionArt(index,i,i%SLOT_SPLIT_BANKS);held[i%SLOT_SPLIT_BANKS]=i;
            }
            if(dirty==2)Slot_SplitMove(art,platform,chosen,1);
            Slot_SplitDraw(art,platform,chosen,256);Slot_Present();dirty=0;
        }
        VBlankIntrWait();UIAudio_Update();scanKeys();down=keysDown();
        if(!armed){if(!keysHeld())armed=1;continue;}
        if(down&KEY_B) {
            UIAudio_PlayBack();
            Slot_SplitMove(art,platform,chosen,0);
            Slot_DropArt();Slot_FillCache();
            slot_old_coverage_safe=0;
            return 0;
        }
        if(down&KEY_A)break;
        if(down&(KEY_LEFT|KEY_RIGHT)) {
            chosen=(chosen+(down&KEY_LEFT?slot_version_count-1:1))%slot_version_count;
            dirty=1;UIAudio_PlaySfx(UI_SFX_MOVE);
        }
    }
    /* Close onto the chosen cartridge; the usual insert carries on from there. */
    Slot_SplitMove(art,platform,chosen,0);
    Slot_ShowVersion(index,chosen);
    slot_old_coverage_safe=0;
    slot_launch_version=chosen;
    return 1;
}
#endif
