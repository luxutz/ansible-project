# Ansible projekti

Miniprojekti: Levykirjasto lite Ansiblella

**Tekijät:** Luukas & Aura

**Tarkoitus:** Levykokoelman verkkosovellus asentuu tyhjälle Debian-koneelle yhdellä Ansible-ajolla. Ajo on idempotentti.

**Varasto:** [repo](https://github.com/luxutz/ansible-project)

![appi](docs/img_app.png)

# Mitä tehtiin

Teimme levykirjastosovelluksen ClaudeAI:lla ja asensimme sen Ansiblella toiselle koneelle. Sovelluksessa voi hakea, lisätä, muokata ja poistaa levyjä. Viivakoodilla voi hakea levyn tiedot Discogsista.

**Huomioita**: 
- Sovelluksessa viivakoodilla haku toimii vain, jos on luonut itselleen **discogs api-avaimen**. Tämä onnistuu <https://discogs.com/settings/developers>. Jotta oman avaimen saa toimimaan on se kirjoitettava tiedostoon: `secrets.yml.example`ja poistettava ".example" loppuosa.

Sovellus on Python/Flask-ohjelma, ja tietokanta on PostgreSQL. Ansible-rooli vinyl asentaa sen kokonaan.

Ansible asentaa myös ufw-palomuurin ja konfiguroi sen sallimaan vain SSH- ja sovellus-sivun yhteydet.

Työnjako luokkakaverin kanssa: 
  - Aura: Tailscalen käyttöönotto ja laitteiden lisäys sinne. Ansible roolit, salasanaton käyttäjä, raportointi
  - Luukas: Ansible roolit (erityisesti ufw) ja raportointi

# Ympäristö

| **Kone**    | **Rooli**  | **Kuvaus**                                                                                     |
| ----------- | ---------- | ---------------------------------------------------------------------------------------------- |
| balsache    | Ohjauskone | NUC, Debian. Ansible, Git ja varasto ovat täällä. Kummallakin tekijällä on oma Linux-käyttäjä. |
| fruitvendor | Kohdekone  | NUC, Debian. Ansible asentaa sovelluksen tänne.                                                |

- Koneet olivat samassa Tailscale-verkossa. Yhteys kohdekoneelle otettiin SSH:lla.
- Omilta koneilta kirjauduttu balsachelle SSH:lla.
- Sovellus kuuntelee porttia 4123.
  
![Kuvakaappaus](docs/IMG_0925.jpeg)  

---

# Ajo:

### Esivalmistelut:

1. Kloonaa projekti: `git@github.com:luxutz/ansible-project.git`
2. Varmista että (ohjaus)koneelle on asennettu paketit: `ansible`, `ssh`, `python3`. Kohdekoneelle: `ssh`sekä `python3`
3. Muokkaa tiedostoja: `ìnventory`(oman kohde koneen ip-osoite) ja `group_vars/all.yml`(ohjauskoneen käyttäjän/käyttäjien joilta ansible halutaan ajaa julkiset SSH-avaimet). 
 

### Asennus ja testaus:

Ajetaan ansible-playbook.

```bash
ansible-playbook site.yml -e @secrets.yml
```

Ajo asensi paketin, loi käyttäjän ja kansiot, kopioi tiedostot ja käynnisti palvelun.

Tarkistettu tulokset kohdekoneella:

```bash
ssh auransible@fruitvendor
systemctl status vinyl --no-pager
sudo status ufw
curl -s localhost:4123/api/records | head -c 200
```

## Idempotenssin testi

Ajettu sama komento uudelleen. Tulos oli:

```bash
fruitvendor : ok=14  changed=0  unreachable=0  failed=0  skipped=0  rescued=0  ignored=0
```

Arvo changed=0 osoitti, että mikään ei muuttunut. Ajo oli idempotentti.

# Ongelmat ja ratkaisut

| **Ongelma**                                             | **Ratkaisu**                                                                                                                                               |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Palvelu ei käynnistynyt, ja jokainen ajo näytti changed | Luin lokin: sudo journalctl -u vinyl. Portti 4123 oli jo toisen ohjelman käytössä. Sammutin siellä pyörineen Docker-kontin komennolla docker compose down. |
| sudo -v luxutz tulosti vain ohjeen                      | Oikea komento on sudo -l -U luxutz.                                                                                                                        |
| git pull epäonnistui: not a git repository              | Olin väärässä kansiossa. git clone loi varaston alikansioon testi. Siirryin sinne komennolla cd testi.                                                     |

----------------------------------------------------------------
# Lähteet:

SQL muistinvirkistys: <https://www.w3schools.com/sql/default.asp>
sudoless user: <https://auriskauris.github.io/LINUX-courses/h2>  
Gitin käyttö <https://git-scm.com/book/en/v2>  
Hello Ansible <https://terokarvinen.com/hello-ansible/> by Tero Karvinen  
ClaudeAI rakenti sovelluksen ja auttoi sovittamaan sen rooleihin.

