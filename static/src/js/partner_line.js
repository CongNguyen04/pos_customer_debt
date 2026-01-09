import { patch } from "@web/core/utils/patch";
import { PartnerLine } from "@point_of_sale/app/screens/partner_list/partner_line/partner_line";

patch(PartnerLine.prototype, {
    setup() {
        super.setup(...arguments)
        console.log('Path successfully in module pos customer debt');
    },
    get isShowHideSettleDebtOrderInvoice() {
        const pos_config = this?.env?.services?.pos?.config
        const is_enabled_debt_backend = pos_config.is_enabled_debt_backend
        if (is_enabled_debt_backend) {
            return true
        }
        return false
    }
})