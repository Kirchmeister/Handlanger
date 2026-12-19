"""Loopback-only multi-round SSH login test using dummy responses."""

import asyncio
import asyncssh
from handlanger import verified


class Challenge(asyncssh.SSHServer):
    def kbdint_auth_supported(self):
        return True

    def get_kbdint_challenge(self, user, lang, submethods):
        self.phase = 1
        return ("", "", "", [("Password:", False)])

    def validate_kbdint_response(self, user, responses):
        if self.phase == 1 and responses == ["test-only"]:
            self.phase = 2
            return ("", "MFA", "", [("Verification code:", False)])
        return self.phase == 2 and responses == ["123456"]


async def main():
    async with asyncssh.listen(
        "127.0.0.1",
        0,
        server_factory=Challenge,
        server_host_keys=[asyncssh.generate_private_key("ssh-ed25519")],
    ) as server:
        profile = dict(host="127.0.0.1", port=server.get_port(), user="demo", key="")

        async def confirm(text):
            return True

        pins = {}
        for cancel in (False, True):
            prompts = []

            async def secret(key, question=None):
                assert not key and question
                prompts.append(question)
                return (
                    ("test-only", True)
                    if question == "Password:"
                    else ("123456", not cancel)
                )

            conn = await verified(profile, pins, confirm, lambda: None, secret)
            assert prompts == ["Password:", "MFA\nVerification code:"], prompts
            assert (conn is None) == cancel
            if conn:
                conn.close()
                await conn.wait_closed()
        print("Two rounds and cancellation passed")


if __name__ == "__main__":
    asyncio.run(main())
