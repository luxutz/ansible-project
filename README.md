# Ansible projekti

Miniprojekti: Levykirjasto lite Ansiblella

**Tekijät:** Lukas & Aura

**Tarkoitus:** Levykokoelman verkkosovellus asentuu tyhjälle Debian-koneelle yhdellä Ansible-ajolla. Ajo on idempotentti.

**Varasto:** [git@github.com:luxutz/testi.git](https://github.com/luxutz/ansible-project/)

**Ruutukaappaus:**

# 1. Mitä tehtiin

Teimme levykirjastosovelluksen ClaudeAI:lla ja asensimme sen Ansiblella toiselle koneelle.

Sovelluksessa voi hakea, lisätä, muokata ja poistaa levyjä. Viivakoodilla voi hakea levyn tiedot Discogsista.

Sovellus on Python/Flask-ohjelma, ja tietokanta on SQLite. Ansible-rooli vinyl asentaa sen kokonaan.

Työnjako luokkakaverin kanssa: 
  - Aura: Tailscalen käyttöönotto ja laitteiden lisäys sinne. Ansible roolit, salasanaton käyttäjä, raportointi

# 2. Ympäristö

| **Kone**    | **Rooli**  | **Kuvaus**                                                                                     |
| ----------- | ---------- | ---------------------------------------------------------------------------------------------- |
| balsache    | Ohjauskone | NUC, Debian. Ansible, Git ja varasto ovat täällä. Kummallakin tekijällä on oma Linux-käyttäjä. |
| fruitvendor | Kohdekone  | NUC, Debian. Ansible asentaa sovelluksen tänne.                                                |

- Koneet olivat samassa Tailscale-verkossa. Yhteys kohdekoneelle otettiin SSH:lla.
- Omilta koneilta kirjauduttu balsachelle SSH:lla.
- Sovellus kuuntelee porttia 4123.
  
![Kuvakaappaus](docs/IMG_0925.jpeg)  

# Ajo:
```
ansible-playbook site.yml -e @secrets.yml
```

Ajo asensi paketin, loi käyttäjän ja kansiot, kopioi tiedostot ja käynnisti palvelun.

Tarkistettu tulokset kohdekoneella:

```
ssh auransible@fruitvendor
systemctl status vinyl --no-pager
curl -s localhost:4123/api/records | head -c 200
```

## Vaihe 9: Idempotenssin testi

Ajettu sama komento uudelleen. Tulos oli:

```
fruitvendor : ok=14  changed=0  unreachable=0  failed=0  skipped=0  rescued=0  ignored=0
```

Arvo changed=0 osoitti, että mikään ei muuttunut. Ajo oli idempotentti.

# 4. Ongelmat ja ratkaisut

| **Ongelma**                                             | **Ratkaisu**                                                                                                                                               |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Palvelu ei käynnistynyt, ja jokainen ajo näytti changed | Luin lokin: sudo journalctl -u vinyl. Portti 4123 oli jo toisen ohjelman käytössä. Sammutin siellä pyörineen Docker-kontin komennolla docker compose down. |
| sudo -v luxutz tulosti vain ohjeen                      | Oikea komento on sudo -l -U luxutz.                                                                                                                        |
| git pull epäonnistui: not a git repository              | Olin väärässä kansiossa. git clone loi varaston alikansioon testi. Siirryin sinne komennolla cd testi.                                                     |

----------------------------------------------------------------
# Lähteet:

sudoless user: <https://auriskauris.github.io/LINUX-courses/h2>  
Gitin käyttö <https://git-scm.com/book/en/v2>  
Hello Ansible <https://terokarvinen.com/hello-ansible/> by Tero Karvinen  
ClaudeAI rakenti sovelluksen ja auttoi sovittamaan sen rooleihin.

