/* A small star on the label of every cartridge that is a favourite. It is drawn
   into the cached artwork, so it scales and moves with the cartridge. */
/* Where this cartridge's original ROM is. */
static unsigned Slot_CartPath(unsigned index,char *path,unsigned size)
{
    char stem[100];int n;
    if(slot_platform==SLOT_FAVOURITES)n=snprintf(path,size,"%s",Slot_FavouriteAt(index)->path);
    else if(pFilename_buffer[index].filesize==SLOT_FOLDER_ENTRY){
        Slot_Stem(index,stem,sizeof(stem));
        n=snprintf(path,size,"%s/%s/%s",slot_folder,stem,pFilename_buffer[index].filename);
    }else n=snprintf(path,size,"%s/%s",slot_folder,pFilename_buffer[index].filename);
    return n>0 && n<(int)size;
}
static unsigned Slot_IsFavourite(unsigned index)
{
    char path[MAX_path_len];unsigned i;
    if(slot_platform==SLOT_FAVOURITES)return 1;
    if(!slot_favourite_list_valid || !slot_favourite_count)return 0;
    if(!Slot_CartPath(index,path,sizeof(path)))return 0;
    for(i=0;i<slot_favourite_count;i++)if(!strcasecmp(Slot_FavouriteAt(i)->path,path))return 1;
    return 0;
}
static void Slot_Star(uint16_t *pixels,unsigned index)
{
    static const char *const star[]={
        "     o     ",
        "    o#o    ",
        "    o#o    ",
        "oooo###oooo",
        "o#########o",
        " oo#####oo ",
        "  o#####o  ",
        "  o##o##o  ",
        " o#oo oo#o ",
        " ooo   ooo "};
    unsigned platform=Slot_GamePlatform(index),width=slot_widths[platform],x,y;
    unsigned left=(platform==0?16+88:15+74)-12,top=platform==0?18:platform==1?33:38;
    if(!Slot_IsFavourite(index))return;
    for(y=0;y<sizeof(star)/sizeof(*star);y++)for(x=0;x<11;x++)
        if(star[y][x]!=' ')pixels[(top+y)*width+left+x]=star[y][x]=='#'?SLOT_RGB(255,206,48):SLOT_RGB(48,32,8);
}
/* Read the list for the stars, without it reporting as the shelf's own error. */
static void Slot_LoadStars(void)
{
    unsigned warning=slot_warning,error=slot_scan_error;
    if(slot_platform!=SLOT_FAVOURITES)Slot_ScanFavourites();
    slot_warning=warning;slot_scan_error=error;
}

/* A flag in the other corner, from the region the cartridge's header gives.
   GBA game codes end in a region letter; GB and GBC only say Japan or not. */
enum {SLOT_NO_FLAG,SLOT_JAPAN,SLOT_USA,SLOT_EUROPE,SLOT_GERMANY,SLOT_FRANCE,SLOT_ITALY,SLOT_SPAIN,SLOT_KOREA,SLOT_CHINA};
static FIL slot_flag_file EWRAM_BSS;
static unsigned short slot_flag_header[0x150/2] EWRAM_BSS; /* the Pro cannot seek: read from the start */
static unsigned Slot_Region(unsigned index)
{
    char path[MAX_path_len];unsigned char code;UINT read=0;unsigned platform=Slot_GamePlatform(index);
    if(!Slot_CartPath(index,path,sizeof(path)))return SLOT_NO_FLAG;
    if(f_open(&slot_flag_file,path,FA_READ)!=FR_OK)return SLOT_NO_FLAG;
    if(f_read(&slot_flag_file,slot_flag_header,sizeof(slot_flag_header),&read)!=FR_OK)read=0;
    f_close(&slot_flag_file);
    if(read<(platform==0?0xB0u:0x14Bu))return SLOT_NO_FLAG;
    code=((const unsigned char*)slot_flag_header)[platform==0?0xAF:0x14A];
    if(platform)return code==0?SLOT_JAPAN:SLOT_NO_FLAG;
    switch(code){
        case 'J':return SLOT_JAPAN; case 'E':return SLOT_USA; case 'P':return SLOT_EUROPE;
        case 'D':return SLOT_GERMANY; case 'F':return SLOT_FRANCE; case 'I':return SLOT_ITALY;
        case 'S':return SLOT_SPAIN; case 'K':return SLOT_KOREA; case 'C':return SLOT_CHINA;
    }
    return SLOT_NO_FLAG;
}
static uint16_t Slot_FlagPixel(unsigned region,unsigned x,unsigned y) /* 11 by 8 */
{
    const uint16_t white=SLOT_RGB(250,250,250),red=SLOT_RGB(206,30,48),blue=SLOT_RGB(24,52,140),
                   gold=SLOT_RGB(255,206,48),black=SLOT_RGB(20,20,20),green=SLOT_RGB(20,140,70);
    int dx=2*(int)x-10,dy=2*(int)y-7,far=dx*dx+dy*dy;
    switch(region){
        case SLOT_JAPAN:return far<=29?red:white;
        case SLOT_USA:return x<5 && y<4?((x+y)&1?white:blue):(y&1?white:red);
        case SLOT_EUROPE:return ((x==5 && (y==1 || y==6)) || (y>=3 && y<=4 && (x==2 || x==8)) ||
                                 ((y==2 || y==5) && (x==3 || x==7)))?gold:blue;
        case SLOT_GERMANY:return y<3?black:y<5?red:gold;
        case SLOT_FRANCE:return x<4?blue:x<7?white:red;
        case SLOT_ITALY:return x<4?green:x<7?white:red;
        case SLOT_SPAIN:return y<2 || y>5?red:gold;
        case SLOT_KOREA:return far<=29?(dy<0?red:blue):white;
        default:return x>=1 && x<=3 && y>=1 && y<=3?gold:red;
    }
}
static void Slot_Flag(uint16_t *pixels,unsigned index)
{
    unsigned platform=Slot_GamePlatform(index),width=slot_widths[platform],x,y;
    unsigned left=(platform==0?16:15)+1,top=platform==0?18:platform==1?33:38;
    unsigned region=Slot_Region(index);
    if(!region)return;
    for(y=0;y<10;y++)for(x=0;x<13;x++)
        pixels[(top+y)*width+left+x]=x && x<12 && y && y<9?Slot_FlagPixel(region,x-1,y-1):SLOT_RGB(48,32,8);
}
/* Everything drawn onto a cartridge's label. */
static void Slot_Badges(uint16_t *pixels,unsigned index){Slot_Star(pixels,index);Slot_Flag(pixels,index);}
