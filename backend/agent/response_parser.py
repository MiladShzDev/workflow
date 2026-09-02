import re


class ResponseParser:


    @staticmethod
    def clean(
        text: str,
    ) -> str:


        if not text:
            return ""



        text = text.strip()



        # حذف اسکریپت های React / Next.js
        text = re.sub(
            r'\$[A-Z]+\=.*?\};',
            '',
            text,
            flags=re.DOTALL,
        )



        # حذف تگ های HTML
        text = re.sub(
            r'<[^>]+>',
            '',
            text,
        )



        # حذف فاصله های اضافی
        text = re.sub(
            r'\n{3,}',
            '\n\n',
            text,
        )



        # حذف خطوط خالی ابتدا و انتها
        text = text.strip()



        return text



    @staticmethod
    def extract(
        response,
    ) -> str:


        if isinstance(
            response,
            dict,
        ):

            if "response" in response:

                return ResponseParser.clean(
                    response["response"]
                )


            if "text" in response:

                return ResponseParser.clean(
                    response["text"]
                )



        if isinstance(
            response,
            str,
        ):

            return ResponseParser.clean(
                response
            )



        return ""