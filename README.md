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

# 3. Vaiheet

## Vaihe 1: Ohjauskoneen valmistelu (balsache)

Nämä tehty omissa kotikansiossa.

```
sudo apt update
sudo apt install ansible
ansible --version
git config --global user.name "Oma Nimi"
git config --global user.email "oma@email.fi"
ssh-keygen -t ed25519 -C "oma@email.fi"
cat ~/.ssh/id_ed25519.pub
```

- Lisätty julkinen avainen GitHubiin (Settings, SSH and GPG keys).

Kloonasimme varaston omiin kotikansioihimme:

```
mkdir -p ~/git
cd ~/git
git clone git@github.com:luxutz/testi.git
cd testi
```

Aura: Tarkistin balsache-koneen sudo-oikeudet komennolla sudo -v. Toisen käyttäjän oikeudet tarkistin komennolla sudo -l -U luxutz.

## Vaihe 2: Kohdekoneen valmistelu (fruitvendor)

Ansible kirjautuu kohdekoneelle SSH-avaimella. Siksi kohdekoneella piti olla SSH-palvelin, Python ja oma käyttäjä.

Luotu kurssiraportin <https://auriskauris.github.io/LINUX-courses/h2> pohjalta auransible-käyttäjä ja lisätty käyttäjän luonti site.yml-tiedostoon ensimmäiseksi, jotta se ajetaan heti alussa. Parityön molempien tekijöiden julkiset avaimet tallennetaan kansioon group_vars/all.yml, josta /auransible/tasks/main.yml hakee avaimet.

Ajo: ansible-playbook site.yml -e ansible_user=aura -K

## Vaihe 3: Varaston pohja

Tein varaston juureen neljä tiedostoa. Ansible lukee ansible.cfg-tiedostosta inventaarion ja roolien polun.

```
cat > ansible.cfg <<'EOF'
[defaults]
inventory = inventory
roles_path = roles
EOF
```

```
cat > inventory <<'EOF'
[web]
fruitvendor ansible_user=auransible
EOF
```

```
cat > site.yml <<'EOF'
- hosts: web
  become: true
  roles:
    - vinyl
EOF
```

```
echo 'secrets.yml' >> .gitignore
```

Lisätty myös README.md-tiedoston.

Testasin yhteyden:

```
ansible all -m ping
ansible-inventory --graph
```

Ping vastasi pong.

## Vaihe 4: Sovellus

Pohjana oli aiemmin Claude-tekoälyn kanssa tekemäni Node/Express-sovellus. Tein siitä kevyemmän version.

- Käyttöliittymä public/index.html pysyi ennallaan.
- Backend rakentui Python/Flaskilla ja SQLitella. Se asentuu apt-paketilla ilman npm-vaihetta.
- Discogs-haku sai tokenin ympäristömuuttujasta DISCOGS_TOKEN.
- Tietokanta alustuu ensimmäisellä käynnistyksellä viidellä demolevyllä.

Luotu roolin kansiot ja kopioin käyttöliittymän niihin:

```
mkdir -p roles/vinyl/{tasks,handlers,defaults,files/public}
cp ~/VinylLibrary/public/index.html roles/vinyl/files/public/
```

Sovellus tallennettu tiedostoon roles/vinyl/files/app.py.

## Vaihe 5: Systemd-yksikkö

Palvelulla on systemd-yksikkö, jotta ohjelma ja flask-sovellus käynnistyy koneen mukana.

```
cat > roles/vinyl/files/vinyl.service <<'EOF'
[Unit]
Description=Vinyl library lite
After=network.target #Käynnistyy vasta kun saa nettiyhteyden
```

```
[Service]
User=vinyl #ohjelmaa ei ajeta rootina
Environment=DATA_DIR=/var/lib/vinyl #kertoo, minne tietokanta tallennetaan
EnvironmentFile=-/etc/vinyl/vinyl.env #hakee Discogs-tokenin (valinnainen)
ExecStart=/usr/bin/python3 /opt/vinyl/app.py #Käynnistää sovelluksen
Restart=on-failure #Käynnistä sovellus, jos se kaatuu
```

```
[Install]
WantedBy=multi-user.target
EOF
```

Rivin EnvironmentFile=- viiva tekee tiedostosta valinnaisen.

## Vaihe 6: Ansible-rooli vinyl

```
cat > roles/vinyl/tasks/main.yml <<'EOF'
- name: Install Flask
  ansible.builtin.apt:
    name: python3-flask
    state: present
    update_cache: true
    cache_valid_time: 3600
```

```
- name: System user vinyl
  ansible.builtin.user:
    name: vinyl
    system: true
    shell: /usr/sbin/nologin
    create_home: false
```

```
- name: App directory
  ansible.builtin.file:
    path: /opt/vinyl
    state: directory
```

```
- name: Data directory
  ansible.builtin.file:
    path: /var/lib/vinyl
    state: directory
    owner: vinyl
    group: vinyl
    mode: "0750" #omistaja ryhmässä vinyl, lue, suorita, kirjoita
```

```
- name: Copy app
  ansible.builtin.copy:
    src: app.py
    dest: /opt/vinyl/app.py
  notify: Restart vinyl
```

```
- name: Copy frontend
  ansible.builtin.copy:
    src: public/
    dest: /opt/vinyl/public/
```

```
- name: Systemd unit
  ansible.builtin.copy:
    src: vinyl.service
    dest: /etc/systemd/system/vinyl.service
  notify: [Reload systemd, Restart vinyl]
```

```
- name: Vinyl service running
  ansible.builtin.service:
    name: vinyl
    state: started
    enabled: true
```

```
- name: Config directory
  ansible.builtin.file:
    path: /etc/vinyl
    state: directory
```

```
- name: Environment file with Discogs token
  ansible.builtin.copy:
    content: |
      DISCOGS_TOKEN={{ discogs_token }}
    dest: /etc/vinyl/vinyl.env
    owner: root
    group: root
    mode: "0600"
  when: discogs_token | length > 0
  no_log: true
  notify: Restart vinyl
EOF
```

```
cat > roles/vinyl/handlers/main.yml <<'EOF'
- name: Reload systemd
  ansible.builtin.systemd:
    daemon_reload: true
```

```
- name: Restart vinyl
  ansible.builtin.service:
    name: vinyl
    state: restarted
EOF
```

```
cat > roles/vinyl/defaults/main.yml <<'EOF'
discogs_token: ""
EOF
```

Handlerit käynnistävät palvelun uudelleen vain, kun tiedosto muuttuu. Se pitää ajon idempotenttina.

## Vaihe 7: Discogs-token

Aura: Loin tokenin osoitteessa discogs.com/settings/developers (Generate new token).

Tallensin tokenin ohjauskoneelle tiedostoon secrets.yml. Tiedosto on .gitignoressa, joten se ei mene gitiin.

```
cat > secrets.yml.example <<'EOF'
discogs_token: "your_discogs_token_here"
EOF
```

```
cat > secrets.yml <<'EOF'
discogs_token: "OMA_TOKEN"
EOF
chmod 600 secrets.yml
git status
```

Komennon git status tulosteessa näkyi secrets.yml.example, mutta ei secrets.yml.

Ansible kirjoitti tokenin kohdekoneelle tiedostoon /etc/vinyl/vinyl.env. Vain root voi lukea sen.

## Vaihe 8: Ajo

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

Palvelu oli active (running) ja API palautti viisi demolevyä. Avasin sovelluksen selaimessa osoitteessa <http://fruitvendor:4123>.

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

