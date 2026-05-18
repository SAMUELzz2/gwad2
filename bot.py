import discord
from discord.ext import commands
import requests
import json

FIREBASE_URL = "https://ttsea-e159d-default-rtdb.firebaseio.com/"
CANAL_ADMINS_ID = 1505774541975326741 
LINK_DISCORD_TRIBU = "https://discord.gg/s4b7TJfYPt"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

def actualizar_estado_firebase(hwid: str, estado: str, discord_tag: str):
    try:
        url = f"{FIREBASE_URL}solicitudes/{hwid}.json"
        datos = {
            "estado": estado,
            "discord_tag": discord_tag
        }
        if estado == "aceptado":
            datos["link_discord"] = LINK_DISCORD_TRIBU
        respuesta = requests.put(url, data=json.dumps(datos), timeout=5)
        return respuesta.status_code == 200
    except Exception as e:
        return False

class VistaSolicitud(discord.ui.View):
    def __init__(self, hwid: str, ip: str, discord_tag: str):
        super().__init__(timeout=None)
        self.hwid = hwid
        self.ip = ip
        self.discord_tag = discord_tag

    @discord.ui.button(label="Aceptar ", style=discord.ButtonStyle.green)
    async def aceptar_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        exito = actualizar_estado_firebase(self.hwid, "aceptado", self.discord_tag)
        if not exito:
            await interaction.response.send_message(" Error crítico: No se pudo actualizar en la Base de Datos.", ephemeral=True)
            return

        for item in self.children:
            item.disabled = True
            
        embed = interaction.message.embeds[0]
        embed.color = discord.Color.green()
        embed.title = " SOLICITUD ACEPTADA EN BASE DE DATOS"
        embed.add_field(name="Aceptado por:", value=interaction.user.mention, inline=False)
        
        await interaction.message.edit(embed=embed, view=self)
        await interaction.response.send_message(
            f"¡Solicitud aprobada para `{self.discord_tag}`! El usuario ya puede ver el link en su app.", 
            ephemeral=True
        )

    @discord.ui.button(label="Rechazar ", style=discord.ButtonStyle.danger)
    async def rechazar_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        exito = actualizar_estado_firebase(self.hwid, "rechazado", self.discord_tag)
        if not exito:
            await interaction.response.send_message(" Error crítico: No se pudo actualizar en la Base de Datos.", ephemeral=True)
            return

        for item in self.children:
            item.disabled = True
            
        embed = interaction.message.embeds[0]
        embed.color = discord.Color.red()
        embed.title = " SOLICITUD RECHAZADA Y BLOQUEADA"
        embed.add_field(name="Rechazado por:", value=interaction.user.mention, inline=False)
        
        await interaction.message.edit(embed=embed, view=self)
        await interaction.response.send_message(
            f"Solicitud rechazada para `{self.discord_tag}`. Su app se cerrará automáticamente en 5s.", 
            ephemeral=True
        )

@bot.command(name="simular_registro")
async def simular_registro(ctx, gamertag: str, discord_user: str, horas: int):
    hwid_simulado = "4C4C4544-004D-4A10-8032-C4C04F435132"
    ip_simulada = "187.137.42.105" 

    actualizar_estado_firebase(hwid_simulado, "pendiente", discord_user)

    embed = discord.Embed(
        title=" Nueva Solicitud de Ingreso a la Tribu",
        description="Un usuario ha enviado sus datos desde la aplicación de escritorio.",
        color=discord.Color.blue()
    )
    embed.add_field(name=" Gamertag / Nick", value=gamertag, inline=True)
    embed.add_field(name=" Discord User", value=discord_user, inline=True)
    embed.add_field(name=" Horas en ARK", value=f"{horas} hrs", inline=True)
    embed.add_field(name=" IP Pública", value=f"`{ip_simulada}`", inline=False)
    embed.add_field(name=" Hardware ID (HWID)", value=f"`{hwid_simulado}`", inline=False)
    embed.set_footer(text="Vigilancia de Tribu v1.0 • El estado actual en Firebase es PENDIENTE.")

    canal_admins = bot.get_channel(CANAL_ADMINS_ID)
    if canal_admins:
        await canal_admins.send(embed=embed, view=VistaSolicitud(hwid_simulado, ip_simulada, discord_user))
        await ctx.send("Simulación enviada al canal de admins.")
    else:
        await ctx.send(embed=embed, view=VistaSolicitud(hwid_simulado, ip_simulada, discord_user))

@bot.event
async def on_ready():
    print(f" Bot listo y conectado como {bot.user}")

bot.run("MTQxODA3NjMxMzQwMjc0MDgzOQ.Ggi4dA.J6TUzyCB5LkN3_XwL7CUdy7KaEjAgtGbru5q6A")