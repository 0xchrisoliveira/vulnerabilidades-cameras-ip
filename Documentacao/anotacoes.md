# Câmera 01 - Modelo genérico
> App: IcSee | MAC: AA:BB:CC:00:11:22 | Homologação: 101792214414
---

## Observações | 01/10/2025

- Possui homologação da ANATEL, porém é genérica e abrangente, não estando relacionada com o fabricante da câmera.
- Fabricante chinês, mas o firmware usado é genérico e usado por diversos fabricantes como um "padrão".
- Ao escanear as portas TCP e UDP usando NMAP, a única porta aberta é a **34567/TCP** registrada com o serviço _dhanalaskshmi_.
- Essa porta se encontra registrada por _EDI Dhanalaskshmi_, que, ao ser "investigada", aparentemente oferece serviços bancários na ásia central.
- Até o momento não foi encontrado maneiras de visualizar as imagens da câmera se não for através de software proprietário, como o app _IcSee_ e o software para PC _VMS_.
- Ao tentar encontrar a câmera na rede usando um programa de identificação de serviços ONVIF na rede, não foi retornado nenhum resultado.
- Mesmo tendo o IP, as credenciais e a o número de porta aberta para comunicação, não foi possível acessar as imagens através do VLC Media Player.
- A primeira tentativa de acesso as imagens da câmera será feita com um ataque _Man-In-The-Middle_ (MITM).

## Man-In-The-Middle | 06/10/2025
> Usado para fazer uma análise de tráfego da rede, se colocando entre o roteador e o dispositivo alvo para capturar pacotes que o app envia para a câmera e consequentemente para o servidor do fabricante e tentar entender como se comunicam.
---
### Ferramentas
1. Kali Linux
2. Wireshark
3. Bettercap
4. Arp Spoofing

#### 1º Passo | Identificar o IP dos "alvos"
- IP do celular (com o APP IcSee em execução)
- Roteador (gateway)
- Kali Linux

O IP do roteador pode ser econtrado através do comando ```ipconfig``` do Windows ou ```ifconfig``` do Linux, sendo ele o endereço de gateway da rede SOHO.
O IP do celular pode ser encontrado tanto nas configurações de Wi-Fi do dispositivo quanto na interface do próprio roteador caso tenha acesso.

#### 2º Passo | Ativar o encaminhamento de pacotes
O Kali Linux por padráo mantém o encaminhamento de pacotes que não pertencem a ele desabilitado. Ao habilitar, o sistema passa a ter permissão de repassar pacotes que originalmente não são para ele.
Para ativar é usado o comando ```sudo sysctl -w net.ipv4.ip_forward=1```.


 #### 3º Passo | "Envenenar" o cache ARP da rede
Nesse passo é necessário 2 terminais abertos no Kali Linux, onde será usado o Arp Spoofing para enganar tanto o celular quanto o roteador, um em cada terminal.~~

No terminal 1: ```sudo arpspoof -i interface_de_rede -t ip_celular ip_roteador```

No terminal 2: ```sudo arpspoof -i interface_de_rede -t ip_roteador ip_celular```

No meu caso, minha interface é a **eth0**, ficando então:

```sudo arpspoof -i eth0 -t 192.168.1.18 192.168.1.1```

```sudo arpspoof -i eth0 -t 192.168.1.1 192.168.1.1```

#### 4º Passo | Usar o Wireshark para capturar os pacotes
Com os dois terminais em execução, basta abrir o Wireshark com ```sudo wireshark``` e capturar os pacotes da interface de rede usada.

Para facilitar é possível usar um filtro no wireshark para visualizar apenas os pacotes capturados da comunicação do celular com o filtro ```ip.addr==192.168.1.18```


## Observações | 08/10/2025
Os passos 3 e 4 foram inconclusivos. Como muitos apps rodam em segundo plano no celular, não foi possível identificar a comunicação da câmera com ele especificamente. 

A abordagem foi mudada com a descoberta do software para pc _VMS_, proprietário do fabricante que permite acesso e controle da câmera a partir de um pc na rede.

Foi feito o mesmo processo de Arp Spoofing, mas dessa vez utilizando o IP da câmera ao inves do IP do celular. Foram então capturados alguns pacotes (Anexo "\wireshark\camera01.pcapng")

## Observações | 19/10/2025
A câmera quando conectada em uma rede local sem acesso à internet, não permite a conexão e configuração no próprio app ou até mesmo no software para computador. O Cloud ID da câmera (<REDACTED_CLOUD_ID>) é reconhecido no app e no software, mas a conexão com a câmera se dá apenas via servidor. No app é dado a opção de enviar as informações de rede via Bluetooth para a câmera, mas mesmo assim, como não há conexão com a internet, a configuração não é concluída.

## Observações | 19/10/2025 | Atualização
Consegui uma conexão em rede local! Foi necessário redefinir a câmera para os padrões de fábrica e conectar ao app previamente em uma rede com acesso à internet. Uma vez a conta logada no app, alterei para a rede local e ativando o Bluetooth, fiz a conexão da câmera na rede local pelo app, mas o mesmo não exibe a câmera. A exibição tanto da imagem da câmera quanto do controle PTZ se dá através do software para windows criado pelo próprio fabricante.

A imagem da câmera tem um leve atraso e em certos momentos trava, mesmo em rede local sem interferências. O PTZ funciona sem nenhum atraso.

## Observações | 09/11/2025
A primeira falha de segurança observada é que qualquer computador na rede pode se conectar a essa câmera usando o software disponibilizado pelo fabricante. Basta estar na mesma rede e fazer a pesquisa de IPv4 no software que ele encontra a camera e já carrega as credenciais de acesso automaticamente.

---
