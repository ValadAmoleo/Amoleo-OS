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

/* A flag in the other corner, from the game folder's region tag: an empty file
   named as No-Intro writes the countries, such as [Europe].txt or
   [USA, Europe].txt. Two countries share the flag, half each. */
enum {SLOT_NO_FLAG,SLOT_JAPAN,SLOT_USA,SLOT_EUROPE,SLOT_GERMANY,SLOT_FRANCE,SLOT_ITALY,SLOT_SPAIN,SLOT_KOREA,SLOT_CHINA,
      SLOT_AUSTRALIA,SLOT_WORLD};
static DIR slot_flag_dir EWRAM_BSS;
static FILINFO slot_flag_info EWRAM_BSS;
static unsigned Slot_Country(const char *name,unsigned length)
{
    static const char *const names[]={"Japan","USA","Europe","Germany","France","Italy","Spain","Korea","China","Australia","World"};
    unsigned i;
    for(i=0;i<sizeof(names)/sizeof(*names);i++)
        if(strlen(names[i])==length && !strncasecmp(names[i],name,length))return i+1;
    return SLOT_NO_FLAG;
}
/* The first country, and the second above it; 0 if the name is not a region tag. */
static unsigned Slot_TagRegion(const char *name)
{
    unsigned length=strlen(name),first,second=0;
    const char *end,*comma;
    if(length<7 || name[0]!='[' || strcasecmp(name+length-5,"].txt"))return SLOT_NO_FLAG;
    end=name+length-5;name++;
    for(comma=name;comma<end && *comma!=',';comma++){}
    first=Slot_Country(name,comma-name);
    if(!first)return SLOT_NO_FLAG;
    if(comma<end){
        const char *next=comma+1,*stop;
        while(*next==' ')next++;
        for(stop=next;stop<end && *stop!=',';stop++){}
        second=Slot_Country(next,stop-next);
    }
    return first|second<<8;
}
static unsigned Slot_Region(unsigned index)
{
    char path[MAX_path_len],*name,*folder;unsigned region=SLOT_NO_FLAG,length;
    if(!Slot_CartPath(index,path,sizeof(path)))return SLOT_NO_FLAG;
    /* Only a game with a folder of its own, named after it, has tags. */
    name=strrchr(path,'/');if(!name)return SLOT_NO_FLAG;
    *name++=0;
    folder=strrchr(path,'/');if(!folder)return SLOT_NO_FLAG;
    folder++;length=strlen(folder);
    if(strncasecmp(folder,name,length) || name[length]!='.' || strchr(name+length+1,'.'))return SLOT_NO_FLAG;
    if(f_opendir(&slot_flag_dir,path)!=FR_OK)return SLOT_NO_FLAG;
    while(!region && f_readdir(&slot_flag_dir,&slot_flag_info)==FR_OK && slot_flag_info.fname[0])
        if(!(slot_flag_info.fattrib&AM_DIR))region=Slot_TagRegion(slot_flag_info.fname);
    f_closedir(&slot_flag_dir);
    return region;
}
static uint16_t Slot_FlagPixel(unsigned region,unsigned x,unsigned y) /* 11 by 8 */
{
    const uint16_t white=SLOT_RGB(250,250,250),red=SLOT_RGB(206,30,48),blue=SLOT_RGB(24,52,140),
                   gold=SLOT_RGB(255,206,48),black=SLOT_RGB(20,20,20),green=SLOT_RGB(20,140,70),
                   sea=SLOT_RGB(60,130,220);
    static const char *const globe[]={
        "   sssss   "," ssllsssss "," sllllslls ","ssllsssllls",
        "ssslsssllss"," sssllsslss"," ssslllsss ","   sssss   "};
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
        case SLOT_AUSTRALIA:
            if(x<5 && y<4)return x==2 || y==1?red:(x==y || x+y==3)?white:blue;
            return (x==8 && (y==1 || y==6)) || (x==9 && y==3) || (x==2 && y==6)?white:blue;
        case SLOT_WORLD:return globe[y][x]=='s'?sea:globe[y][x]=='l'?green:white;
        default:return x>=1 && x<=3 && y>=1 && y<=3?gold:red;
    }
}
static void Slot_Flag(uint16_t *pixels,unsigned index)
{
    unsigned platform=Slot_GamePlatform(index),width=slot_widths[platform],x,y;
    unsigned left=(platform==0?16:15)+1,top=platform==0?18:platform==1?33:38;
    unsigned region=Slot_Region(index),first=region&255,second=region>>8;
    if(!first)return;
    for(y=0;y<10;y++)for(x=0;x<13;x++)
        pixels[(top+y)*width+left+x]=x && x<12 && y && y<9?
            Slot_FlagPixel(second && x>6?second:first,x-1,y-1):SLOT_RGB(48,32,8);
}
/* Everything drawn onto a cartridge's label. */
static void Slot_Badges(uint16_t *pixels,unsigned index){Slot_Star(pixels,index);Slot_Flag(pixels,index);}
