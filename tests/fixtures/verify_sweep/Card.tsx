import { Box } from "@mui/material";

const BRAND = "#00ff00";
export const Card = () => (
  <Box sx={{ color: "#ff0000", width: 300, p: 2 }} bg="#f00" p="13px" className="bg-[#123456] p-4">
    <a href="#fff">Mở</a>
    <span title="Issue #123">Mã</span>
    <stop stopColor="#abcdef" />
    <style>{`.x { color: #f0f0f0; }`}</style>
  </Box>
);
