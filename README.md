# Indigo Delfin Studio

Desktop aplikacija za automatski video remix workflow:

- upises poznato ime ili temu
- aplikacija pronadje YouTube rezultate preko `yt-dlp`
- pretraga koristi flat scan kandidata, pa pojedinacni nedostupni video ne prekida posao
- preskace YouTube videe duze od 10 minuta
- cilja 15 dobrih videa i nastavlja sa dostupnim kvalitetnim izvorima ako ih ima manje
- automatski trazi 4K prvo, zatim 1440p i 1080p; nizi kvalitet odbija
- ako pojedinacni video nema trazeni kvalitet, preskace ga bez prekida cijelog posla
- koristi brzi flat scan, paralelne download fragmente i GPU encoder kad ga FFmpeg podrzava
- prije downloada provjerava realne formate izvora i pamti lose izvore tokom runa
- preskace uklonjene, privatne i trenutno nedostupne videe te koristi rezervne kandidate
- pravi brze sports rezove iz pocetka, sredine i kraja videa
- ne pravi dugi remix iz jednog-dva izvora; trazi vise razlicitih kvalitetnih izvora
- mijesa redoslijed rezova
- dodaje jaci sports edit: source cleanup, deband/denoise, punch color, CAS/unsharp sharpening, brzi hook, kraci rezovi, speed mix i FFmpeg prelaze
- renderuje 1440x2560 vertikalni output kad izaberes 1440p/2160p izvorni kvalitet
- prvih nekoliko sekundi koristi brzi hook cut
- izbjegava isti video izvor dva puta zaredom kad ima vise izvora
- eksportuje vertikalni MP4 do 2 minute u `exports/`
- UI koristi banner sliku, kompaktan log i flip-style progress brojac

## Vazno

Koristi ovo samo za vlastite, licencirane, public-domain ili drugacije dozvoljene video materijale. YouTube download i remix tudjih snimaka moze krsiti autorska prava ili pravila platforme.

## Potrebno

- Python 3.11+
- `yt-dlp`
- `imageio-ffmpeg` ili `ffmpeg` u PATH-u

## Pokretanje

```powershell
python .\video_remix_studio.py
```

Ili dvoklik na `run.bat`.

Ako Python paketi nekad nedostaju:

```powershell
pip install -r requirements.txt
```

Ako YouTube izbaci "Sign in to confirm you're not a bot", aplikacija ce preskociti blokirane rezultate
i probati druge javno dostupne videe.

## Folderi

- `workspace/downloads/` - preuzeti izvorni videi
- `workspace/segments/` - privremeni rezovi
- `exports/` - finalni MP4 fajlovi
