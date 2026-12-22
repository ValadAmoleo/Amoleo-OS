/* A small star on the label of every cartridge that is a favourite. It is drawn
   into the cached artwork, so it scales and moves with the cartridge. */
static unsigned Slot_IsFavourite(unsigned index)
{
    char path[MAX_path_len],stem[100];unsigned i;int n;
    if(slot_platform==SLOT_FAVOURITES)return 1;
    if(!slot_favourite_list_valid || !slot_favourite_count)return 0;
    if(pFilename_buffer[index].filesize==SLOT_FOLDER_ENTRY){
        Slot_Stem(index,stem,sizeof(stem));
        n=snprintf(path,sizeof(path),"%s/%s/%s",slot_folder,stem,pFilename_buffer[index].filename);
    }else n=snprintf(path,sizeof(path),"%s/%s",slot_folder,pFilename_buffer[index].filename);
    if(n<=0 || n>=(int)sizeof(path))return 0;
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
