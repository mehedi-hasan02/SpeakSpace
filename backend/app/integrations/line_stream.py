from livekit.agents import tts


class WholeLineStream(tts.SynthesizeStream):
    async def read_text(self) -> str:
        parts: list[str] = []
        async for data in self._input_ch:
            if isinstance(data, str):
                parts.append(data)
        return " ".join("".join(parts).split())
