from agent.router.provider_capabilities import Capability


class CapabilityMapper:


    def map_task(
        self,
        task_type: str,
        text: str,
    ):

        text = text.lower()

        capabilities = []


        if task_type == "coding":
            capabilities.append(
                Capability.CODING
            )


        if any(
            word in text
            for word in [
                "architecture",
                "design system",
                "structure",
                "معماری",
                "ساختار",
            ]
        ):
            capabilities.append(
                Capability.ARCHITECTURE
            )


        if any(
            word in text
            for word in [
                "search",
                "research",
                "latest",
                "documentation",
                "بررسی",
                "تحقیق",
                "آخرین",
            ]
        ):
            capabilities.extend(
                [
                    Capability.SEARCH,
                    Capability.RESEARCH,
                ]
            )


        if any(
            word in text
            for word in [
                "ui",
                "design",
                "interface",
                "رابط",
                "ظاهر",
            ]
        ):
            capabilities.append(
                Capability.UI_DESIGN
            )


        if any(
            word in text
            for word in [
                "debug",
                "error",
                "bug",
                "خطا",
            ]
        ):
            capabilities.append(
                Capability.DEBUGGING
            )


        return list(
            dict.fromkeys(capabilities)
        )