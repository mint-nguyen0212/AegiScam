import { setupServer } from "msw/node";

import { handlers } from "@/mocks/handlers";

/** Server MSW cho test, dùng cùng handler với dev để kiểm tra handler đúng contract. */
export const server = setupServer(...handlers);
